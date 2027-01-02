"""Configurable, non-blocking rest-gap advisories for manager roster review.

This module does not encode Belgian legal minima and never rejects a roster.
The venue's approved policy supplies the threshold; a manager must review each
advisory before publication. All comparisons use UTC instants.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from staff_roster import Shift


@dataclass(frozen=True)
class RestGapAdvisory:
    venue_id: str
    staff_id: str
    earlier_shift_id: str
    later_shift_id: str
    actual_rest_minutes: int
    required_rest_minutes: int


def find_short_rest_gaps(
    shifts: Iterable[Shift], *, minimum_rest_minutes: int
) -> list[RestGapAdvisory]:
    """Return adjacent-shift gaps below a caller-configured threshold.

    This is informational only. It deliberately does not assume a universal
    statutory threshold, infer employee health, or apply sanctions.
    """
    if type(minimum_rest_minutes) is not int or minimum_rest_minutes < 0:
        raise ValueError("minimum_rest_minutes must be a non-negative integer")

    by_staff: dict[tuple[str, str], list[tuple[datetime, datetime, Shift]]] = defaultdict(list)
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
        if (not isinstance(start, datetime) or not isinstance(end, datetime)
                or start.tzinfo is None or end.tzinfo is None
                or start.utcoffset() is None or end.utcoffset() is None):
            raise ValueError("shift times must be timezone-aware")
        if end <= start:
            raise ValueError("shift end must be after start")
        by_staff[(shift.venue_id, shift.staff_id)].append(
            (start.astimezone(timezone.utc), end.astimezone(timezone.utc), shift)
        )

    advisories: list[RestGapAdvisory] = []
    for (venue_id, staff_id), entries in by_staff.items():
        entries.sort(key=lambda entry: (entry[0], entry[1], entry[2].id))
        for earlier, later in zip(entries, entries[1:]):
            gap_minutes = int((later[0] - earlier[1]).total_seconds() // 60)
            if gap_minutes < minimum_rest_minutes:
                advisories.append(RestGapAdvisory(
                    venue_id, staff_id, earlier[2].id, later[2].id,
                    gap_minutes, minimum_rest_minutes,
                ))
    return advisories
