"""Pure roster conflict rules; persistence and authorization belong to the API layer."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass(frozen=True)
class Shift:
    id: str
    venue_id: str
    employee_id: str
    starts_at: datetime
    ends_at: datetime


def validate_shift(shift: Shift) -> None:
    for field in ("id", "venue_id", "employee_id"):
        value = getattr(shift, field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
    for field in ("starts_at", "ends_at"):
        value = getattr(shift, field)
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(f"{field} must be timezone-aware")
    if shift.ends_at <= shift.starts_at:
        raise ValueError("ends_at must be later than starts_at")


def conflicting_shift_ids(candidate: Shift, existing: Iterable[Shift]) -> tuple[str, ...]:
    """Return overlapping shifts for the same venue-scoped employee.

    Intervals are half-open [start, end), so adjacent shifts do not conflict.
    Aware datetimes are compared by instant, including shifts across DST offsets.
    """
    validate_shift(candidate)
    conflicts: set[str] = set()
    for other in existing:
        validate_shift(other)
        if other.id == candidate.id:
            continue
        if other.venue_id != candidate.venue_id or other.employee_id != candidate.employee_id:
            continue
        if candidate.starts_at < other.ends_at and other.starts_at < candidate.ends_at:
            conflicts.add(other.id)
    return tuple(sorted(conflicts))
