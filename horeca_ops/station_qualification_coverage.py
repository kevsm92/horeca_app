"""Station-level coverage gated by exact, shift-valid qualification evidence.

This is a planning projection only. Callers must provide server-authorized,
venue-filtered shift and qualification records. No employee-level result is
returned, and no roster mutation or disciplinary decision is performed.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone

from qualification_station_eligibility import (
    QualificationRecord,
    QualificationRequirement,
    evaluate_station_eligibility,
)
from horeca_ops.station_coverage import ShiftCoverageRecord


@dataclass(frozen=True)
class StationQualificationCoverage:
    station_id: str
    scheduled_staff: int
    actually_present_staff: int
    eligible_scheduled_staff: int
    eligible_present_staff: int
    ineligible_scheduled_staff: int
    unknown_policy_scheduled_staff: int


def aggregate_qualified_station_coverage(
    *,
    records: Sequence[ShiftCoverageRecord],
    qualification_records_by_staff: Mapping[str, tuple[QualificationRecord, ...]],
    required_qualifications_by_station: Mapping[str, tuple[QualificationRequirement, ...] | None],
    server_venue_id: str,
    at: datetime,
) -> tuple[StationQualificationCoverage, ...]:
    """Aggregate staff who meet station requirements for the complete shift.

    Missing station policy is unknown, not an empty/no-requirements policy.
    Explicit empty requirements are eligible. A credential must remain valid
    through the shift end. A scheduled shift never establishes presence;
    presence requires an explicit open kiosk punch.
    """
    if not isinstance(server_venue_id, str) or not server_venue_id.strip():
        raise ValueError("server_venue_id required")
    if not isinstance(at, datetime) or at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("aggregation time must be timezone-aware")
    instant = at.astimezone(timezone.utc)
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)):
        raise ValueError("records must be a sequence")
    if not isinstance(qualification_records_by_staff, Mapping):
        raise ValueError("qualification records must be a mapping")
    if not isinstance(required_qualifications_by_station, Mapping):
        raise ValueError("station requirements must be a mapping")

    staff_by_station: dict[str, dict[str, tuple[bool, bool, bool]]] = {}
    for record in records:
        if not isinstance(record, ShiftCoverageRecord):
            raise ValueError("records must contain ShiftCoverageRecord values")
        if record.venue_id != server_venue_id:
            continue
        if not all(isinstance(value, str) and value.strip()
                   for value in (record.staff_id, record.station_id)):
            raise ValueError("staff and station identifiers required")
        for value, field in ((record.starts_at, "shift start"), (record.ends_at, "shift end")):
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{field} must be timezone-aware")
        start = record.starts_at.astimezone(timezone.utc)
        end = record.ends_at.astimezone(timezone.utc)
        if end <= start:
            raise ValueError("shift interval must be positive")
        if not (start <= instant < end):
            continue

        present = False
        if record.clocked_out_at is not None and record.clocked_in_at is None:
            raise ValueError("clock-out requires a clock-in")
        if record.clocked_in_at is not None:
            if record.clocked_in_at.tzinfo is None or record.clocked_in_at.utcoffset() is None:
                raise ValueError("clock-in must be timezone-aware")
            clocked_in = record.clocked_in_at.astimezone(timezone.utc)
            if clocked_in > instant:
                raise ValueError("clock-in cannot be in the future")
            if record.clocked_out_at is None:
                present = True
            else:
                if record.clocked_out_at.tzinfo is None or record.clocked_out_at.utcoffset() is None:
                    raise ValueError("clock-out must be timezone-aware")
                clocked_out = record.clocked_out_at.astimezone(timezone.utc)
                if clocked_out < clocked_in:
                    raise ValueError("clock-out precedes clock-in")
                present = clocked_out > instant

        policy = required_qualifications_by_station.get(record.station_id)
        evidence = qualification_records_by_staff.get(record.staff_id, ())
        if not isinstance(evidence, tuple):
            raise ValueError("staff qualification evidence must be a tuple")
        decision = evaluate_station_eligibility(
            required_qualifications=policy,
            records=evidence,
            shift_start=record.starts_at,
            shift_end=record.ends_at,
        )
        eligible = decision.reason == "ELIGIBLE"
        unknown_policy = decision.reason == "POLICY_UNAVAILABLE"
        values = (present, eligible, unknown_policy)
        station_rows = staff_by_station.setdefault(record.station_id, {})
        previous = station_rows.get(record.staff_id)
        if previous is not None and previous != values:
            raise ValueError("conflicting active station assignments for staff member")
        station_rows[record.staff_id] = values

    result = []
    for station_id, staff in sorted(staff_by_station.items()):
        scheduled = len(staff)
        present = sum(1 for is_present, _, _ in staff.values() if is_present)
        eligible_scheduled = sum(1 for _, eligible, _ in staff.values() if eligible)
        eligible_present = sum(1 for is_present, eligible, _ in staff.values()
                               if is_present and eligible)
        unknown = sum(1 for _, _, policy_unknown in staff.values() if policy_unknown)
        result.append(StationQualificationCoverage(
            station_id=station_id,
            scheduled_staff=scheduled,
            actually_present_staff=present,
            eligible_scheduled_staff=eligible_scheduled,
            eligible_present_staff=eligible_present,
            ineligible_scheduled_staff=scheduled - eligible_scheduled - unknown,
            unknown_policy_scheduled_staff=unknown,
        ))
    return tuple(result)
