"""Fail-closed overlap detection for venue-scoped staff shift drafts.

This is a domain validation primitive, not an HTTP endpoint or persistence layer.
Callers must supply the authenticated actor's server-resolved venue elsewhere.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass(frozen=True)
class ShiftInterval:
    shift_id: str
    staff_id: str
    venue_id: str
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class ShiftConflict:
    staff_id: str
    first_shift_id: str
    second_shift_id: str


def _require_aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")


def find_shift_conflicts(
    *, shifts: Iterable[ShiftInterval], server_venue_id: str
) -> tuple[ShiftConflict, ...]:
    """Return overlapping shifts for the same staff member in this venue.

    Intervals are half-open [start, end): shifts that meet exactly at a
    boundary do not conflict. UTC offsets are compared by datetime semantics,
    so cross-midnight and differing-offset timestamps are handled correctly.
    Foreign-venue rows are ignored before their contents are inspected.
    """
    if not isinstance(server_venue_id, str) or not server_venue_id.strip():
        raise ValueError("server_venue_id must be a non-empty string")

    scoped: list[ShiftInterval] = []
    seen_ids: set[str] = set()
    for shift in shifts:
        if not isinstance(shift, ShiftInterval):
            raise ValueError("shifts must contain ShiftInterval values")
        if shift.venue_id != server_venue_id:
            continue
        if not all(
            isinstance(value, str) and value.strip()
            for value in (shift.shift_id, shift.staff_id, shift.venue_id)
        ):
            raise ValueError("shift, staff and venue identifiers must be non-empty")
        if shift.shift_id in seen_ids:
            raise ValueError("shift identifiers must be unique within the venue")
        seen_ids.add(shift.shift_id)
        _require_aware(shift.starts_at, "starts_at")
        _require_aware(shift.ends_at, "ends_at")
        if shift.ends_at <= shift.starts_at:
            raise ValueError("shift end must be after shift start")
        scoped.append(shift)

    by_staff: dict[str, list[ShiftInterval]] = {}
    for shift in scoped:
        by_staff.setdefault(shift.staff_id, []).append(shift)

    conflicts: list[ShiftConflict] = []
    for staff_id, records in by_staff.items():
        records.sort(key=lambda item: (item.starts_at, item.ends_at, item.shift_id))
        active: list[ShiftInterval] = []
        for current in records:
            active = [prior for prior in active if prior.ends_at > current.starts_at]
            for prior in active:
                if prior.starts_at < current.ends_at:
                    first, second = sorted((prior.shift_id, current.shift_id))
                    conflicts.append(ShiftConflict(staff_id, first, second))
            active.append(current)

    return tuple(
        sorted(conflicts, key=lambda item: (item.staff_id, item.first_shift_id, item.second_shift_id))
    )
