"""Pure weekly-roster validation rules; no persistence or attendance side effects."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping


def find_staff_shift_overlaps(shifts: Iterable[Mapping[str, Any]]) -> tuple[tuple[str, str], ...]:
    """Return sorted pairs of shift IDs overlapping for the same staff member.

    Bounds must be timezone-aware datetimes. Intervals are half-open [start, end),
    so adjacent shifts are allowed. Cross-midnight and DST fallback shifts are
    compared as absolute instants. This function never infers attendance or mutates data.
    """
    normalized: list[tuple[str, str, datetime, datetime]] = []
    seen_ids: set[str] = set()
    for shift in shifts:
        shift_id = shift.get("id")
        staff_id = shift.get("staff_id")
        start = shift.get("start_at")
        end = shift.get("end_at")
        if not isinstance(shift_id, str) or not shift_id.strip() or shift_id in seen_ids:
            raise ValueError("shift IDs must be unique non-empty strings")
        if not isinstance(staff_id, str) or not staff_id.strip():
            raise ValueError("staff_id must be a non-empty string")
        if not isinstance(start, datetime) or not isinstance(end, datetime):
            raise ValueError("shift bounds must be datetimes")
        if start.tzinfo is None or start.utcoffset() is None or end.tzinfo is None or end.utcoffset() is None:
            raise ValueError("shift bounds must be timezone-aware")
        start_utc = start.astimezone(timezone.utc)
        end_utc = end.astimezone(timezone.utc)
        if end_utc <= start_utc:
            raise ValueError("end_at must be later than start_at")
        seen_ids.add(shift_id)
        normalized.append((shift_id, staff_id, start_utc, end_utc))

    conflicts: set[tuple[str, str]] = set()
    for index, left in enumerate(normalized):
        for right in normalized[index + 1:]:
            if left[1] != right[1]:
                continue
            # Half-open intervals: touching endpoints are not a conflict.
            if left[2] < right[3] and right[2] < left[3]:
                conflicts.add(tuple(sorted((left[0], right[0]))))
    return tuple(sorted(conflicts))
