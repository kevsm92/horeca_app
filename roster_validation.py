"""Pure validation helpers for weekly staff roster edits."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Iterable

from staff_roster import Shift


def validate_shift_conflicts(shifts: Iterable[Shift]) -> None:
    """Reject overlapping shifts for one staff member at one venue.

    Intervals are half-open [starts_at, ends_at): adjacent shifts are allowed.
    UTC comparison handles offsets and cross-midnight shifts consistently.
    """
    by_staff: dict[tuple[str, str], list[Shift]] = defaultdict(list)
    seen_ids: set[str] = set()

    for shift in shifts:
        if not isinstance(shift, Shift):
            raise TypeError("all entries must be Shift instances")
        if not shift.id or not shift.staff_id or not shift.venue_id:
            raise ValueError("shift, staff and venue identifiers are required")
        if shift.id in seen_ids:
            raise ValueError("duplicate shift id")
        seen_ids.add(shift.id)

        start, end = shift.starts_at, shift.ends_at
        if (
            not isinstance(start, datetime)
            or not isinstance(end, datetime)
            or start.tzinfo is None
            or end.tzinfo is None
            or start.utcoffset() is None
            or end.utcoffset() is None
        ):
            raise ValueError("shift times must be timezone-aware")
        if end <= start:
            raise ValueError("shift end must be after start")

        by_staff[(shift.venue_id, shift.staff_id)].append(shift)

    for entries in by_staff.values():
        entries.sort(key=lambda item: item.starts_at.astimezone().timestamp())
        previous: Shift | None = None
        for current in entries:
            if previous is not None and current.starts_at < previous.ends_at:
                raise ValueError(
                    f"overlapping shifts for staff member {current.staff_id}"
                )
            if previous is None or current.ends_at > previous.ends_at:
                previous = current
