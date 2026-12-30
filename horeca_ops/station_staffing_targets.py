"""Planning-only comparison of station coverage with venue-approved targets."""
from __future__ import annotations
from dataclasses import dataclass
from collections.abc import Mapping, Sequence
from .station_coverage import StationCoverage

@dataclass(frozen=True)
class StationStaffingAssessment:
    station_id: str
    required_staff: int
    scheduled_staff: int
    actually_present_staff: int
    scheduled_gap: int
    present_gap: int
    status: str


def assess_station_staffing(*, coverage: Sequence[StationCoverage] | None,
                            required_staff_by_station: Mapping[str, int]) -> tuple[StationStaffingAssessment, ...] | None:
    """Compare explicit coverage with configured targets; never infer legal minima.

    None coverage means source data is unavailable. An empty sequence means zero
    observations. Target-only stations are included with zero observed staff.
    """
    if coverage is not None and not isinstance(coverage, (tuple, list)):
        raise ValueError("coverage must be a sequence or None")
    if not isinstance(required_staff_by_station, Mapping):
        raise ValueError("required_staff_by_station must be a mapping")
    targets: dict[str, int] = {}
    for station_id, target in required_staff_by_station.items():
        if not isinstance(station_id, str) or not station_id.strip():
            raise ValueError("station identifiers must be non-empty strings")
        if not isinstance(target, int) or isinstance(target, bool) or target < 0:
            raise ValueError("staffing targets must be non-negative integers")
        targets[station_id] = target
    if coverage is None:
        return None
    observed: dict[str, StationCoverage] = {}
    for item in coverage:
        if not isinstance(item, StationCoverage):
            raise ValueError("coverage must contain StationCoverage values")
        if not isinstance(item.station_id, str) or not item.station_id.strip():
            raise ValueError("coverage station identifiers must be non-empty strings")
        if item.station_id in observed:
            raise ValueError("coverage must contain at most one row per station")
        for value in (item.scheduled_staff, item.actually_present_staff):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError("coverage counts must be non-negative integers")
        if item.actually_present_staff > item.scheduled_staff:
            raise ValueError("actually present staff cannot exceed scheduled staff")
        observed[item.station_id] = item
    result = []
    for station_id in sorted(set(targets) | set(observed)):
        target = targets.get(station_id, 0)
        row = observed.get(station_id)
        scheduled = row.scheduled_staff if row else 0
        present = row.actually_present_staff if row else 0
        result.append(StationStaffingAssessment(station_id, target, scheduled, present,
            max(0, target - scheduled), max(0, target - present),
            "below_target" if present < target else "at_or_above_target"))
    return tuple(result)
