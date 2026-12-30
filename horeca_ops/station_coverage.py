"""Venue-scoped station coverage from explicit shifts and kiosk punches."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

@dataclass(frozen=True)
class ShiftCoverageRecord:
    staff_id: str
    venue_id: str
    station_id: str
    starts_at: datetime
    ends_at: datetime
    clocked_in_at: datetime | None = None
    clocked_out_at: datetime | None = None
    shift_id: str | None = None

@dataclass(frozen=True)
class StationCoverage:
    station_id: str
    scheduled_staff: int
    actually_present_staff: int

def _aware(value: datetime, field: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")

def aggregate_station_coverage(*, records: Iterable[ShiftCoverageRecord],
                               server_venue_id: str, at: datetime) -> tuple[StationCoverage, ...]:
    """Count active scheduled staff and explicit currently-open kiosk punches per station."""
    _aware(at, "at")
    if not isinstance(server_venue_id, str) or not server_venue_id.strip():
        raise ValueError("server_venue_id must be a non-empty string")
    scheduled: dict[str, set[str]] = {}
    present: dict[str, set[str]] = {}
    for record in records:
        if not isinstance(record, ShiftCoverageRecord):
            raise ValueError("records must contain ShiftCoverageRecord values")
        if record.venue_id != server_venue_id:
            continue
        if not all(isinstance(v, str) and v.strip() for v in (record.staff_id, record.venue_id, record.station_id)):
            raise ValueError("staff, venue and station identifiers must be non-empty")
        _aware(record.starts_at, "starts_at")
        _aware(record.ends_at, "ends_at")
        if record.ends_at <= record.starts_at:
            raise ValueError("shift end must be after shift start")
        if record.clocked_in_at is not None:
            _aware(record.clocked_in_at, "clocked_in_at")
        if record.clocked_out_at is not None:
            _aware(record.clocked_out_at, "clocked_out_at")
        if record.clocked_out_at is not None and record.clocked_in_at is None:
            raise ValueError("clock-out requires a clock-in")
        if record.clocked_in_at is not None and record.clocked_in_at > at:
            raise ValueError("clock-in cannot be in the future relative to aggregation")
        if record.clocked_out_at is not None and record.clocked_out_at < record.clocked_in_at:
            raise ValueError("clock-out cannot precede clock-in")
        if record.starts_at <= at < record.ends_at:
            scheduled.setdefault(record.station_id, set()).add(record.staff_id)
            if record.clocked_in_at is not None and record.clocked_in_at <= at and (record.clocked_out_at is None or record.clocked_out_at > at):
                present.setdefault(record.station_id, set()).add(record.staff_id)
    return tuple(StationCoverage(station, len(staff), len(present.get(station, set())))
                 for station, staff in sorted(scheduled.items()))
