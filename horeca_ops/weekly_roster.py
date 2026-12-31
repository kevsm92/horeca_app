"""Read-only, venue-scoped weekly roster projection (no HTTP or persistence)."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

@dataclass(frozen=True)
class ShiftRecord:
    shift_id: str
    venue_id: str
    staff_id: str
    staff_label: str
    role: str
    station_id: str | None
    starts_at: datetime
    ends_at: datetime
    clocked_in_at: datetime | None = None
    clocked_out_at: datetime | None = None

@dataclass(frozen=True)
class RosterShift:
    shift_id: str
    staff_id: str
    staff_label: str
    role: str
    station_id: str | None
    starts_at: datetime
    ends_at: datetime
    attendance: str

def _aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")

def project_weekly_roster(*, records: Iterable[ShiftRecord], server_venue_id: str,
                          window_start: datetime, window_end: datetime) -> tuple[RosterShift, ...]:
    """Project shifts overlapping a half-open week window for the server venue.

    The caller must resolve server_venue_id from an authenticated principal.
    Scheduled shifts never imply attendance: only explicit open kiosk punches
    produce clocked-in; missing punches remain not-clocked-in.
    """
    if not isinstance(server_venue_id, str) or not server_venue_id.strip():
        raise ValueError("server_venue_id must be a non-empty string")
    _aware(window_start, "window_start")
    _aware(window_end, "window_end")
    if window_end <= window_start:
        raise ValueError("window_end must be after window_start")
    result: list[RosterShift] = []
    seen: set[str] = set()
    for record in records:
        if not isinstance(record, ShiftRecord):
            raise ValueError("records must contain ShiftRecord values")
        if record.venue_id != server_venue_id:
            continue
        for field in ("shift_id", "staff_id", "staff_label", "role"):
            value = getattr(record, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if record.station_id is not None and (not isinstance(record.station_id, str) or not record.station_id.strip()):
            raise ValueError("station_id must be a non-empty string or None")
        if record.shift_id in seen:
            raise ValueError("duplicate shift_id in venue roster")
        _aware(record.starts_at, "starts_at")
        _aware(record.ends_at, "ends_at")
        if record.ends_at <= record.starts_at:
            raise ValueError("shift end must be after shift start")
        if record.clocked_in_at is not None:
            _aware(record.clocked_in_at, "clocked_in_at")
            if record.clocked_in_at > record.ends_at:
                raise ValueError("clock-in cannot be after shift end")
        if record.clocked_out_at is not None:
            _aware(record.clocked_out_at, "clocked_out_at")
            if record.clocked_in_at is None:
                raise ValueError("clock-out requires a clock-in")
            if record.clocked_out_at < record.clocked_in_at:
                raise ValueError("clock-out cannot precede clock-in")
        if record.starts_at < window_end and record.ends_at > window_start:
            seen.add(record.shift_id)
            attendance = "clocked-in" if record.clocked_in_at is not None and record.clocked_out_at is None else (
                "clocked-out" if record.clocked_out_at is not None else "not-clocked-in")
            result.append(RosterShift(
                shift_id=record.shift_id, staff_id=record.staff_id,
                staff_label=record.staff_label, role=record.role,
                station_id=record.station_id, starts_at=record.starts_at,
                ends_at=record.ends_at, attendance=attendance))
    return tuple(sorted(result, key=lambda item: (item.starts_at, item.staff_id, item.shift_id)))
