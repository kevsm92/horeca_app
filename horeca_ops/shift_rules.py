"""Pure validation rules for venue-scoped planned staff shifts.

This module does not record attendance or authorize roster mutations.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable


@dataclass(frozen=True)
class ShiftWindow:
    venue_id: str
    staff_id: str
    starts_at: datetime
    ends_at: datetime


def _utc(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def validate_shift_window(shift: ShiftWindow) -> None:
    if not isinstance(shift.venue_id, str) or not shift.venue_id.strip():
        raise ValueError("venue_id must be a non-empty string")
    if not isinstance(shift.staff_id, str) or not shift.staff_id.strip():
        raise ValueError("staff_id must be a non-empty string")
    if _utc(shift.ends_at, "ends_at") <= _utc(shift.starts_at, "starts_at"):
        raise ValueError("ends_at must be later than starts_at")


def find_staff_shift_conflict(
    candidate: ShiftWindow, existing: Iterable[ShiftWindow]
) -> ShiftWindow | None:
    """Return the first overlapping shift for this venue-scoped staff identity.

    Intervals are half-open [start, end): back-to-back shifts are permitted.
    UTC comparison handles differing offsets and cross-midnight windows.
    No legal maximum shift duration is assumed here.
    """
    validate_shift_window(candidate)
    candidate_start = _utc(candidate.starts_at, "starts_at")
    candidate_end = _utc(candidate.ends_at, "ends_at")
    for shift in existing:
        validate_shift_window(shift)
        if shift.venue_id != candidate.venue_id or shift.staff_id != candidate.staff_id:
            continue
        start = _utc(shift.starts_at, "starts_at")
        end = _utc(shift.ends_at, "ends_at")
        if candidate_start < end and start < candidate_end:
            return shift
    return None


def find_staff_shift_conflicts(
    candidate: ShiftWindow, existing: Iterable[ShiftWindow]
) -> tuple[ShiftWindow, ...]:
    """Return every overlapping shift for this venue-scoped staff identity.

    Results are ordered by UTC start then UTC end, independent of input order.
    Half-open intervals allow adjacent shifts. Foreign staff/venue rows are
    ignored; all supplied rows are still validated before being considered.
    """
    validate_shift_window(candidate)
    candidate_start = _utc(candidate.starts_at, "starts_at")
    candidate_end = _utc(candidate.ends_at, "ends_at")
    conflicts = []
    for shift in existing:
        validate_shift_window(shift)
        if shift.venue_id != candidate.venue_id or shift.staff_id != candidate.staff_id:
            continue
        start = _utc(shift.starts_at, "starts_at")
        end = _utc(shift.ends_at, "ends_at")
        if candidate_start < end and start < candidate_end:
            conflicts.append((start, end, shift))
    conflicts.sort(key=lambda item: (item[0], item[1]))
    return tuple(item[2] for item in conflicts)
