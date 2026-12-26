"""Timezone-safe shift interval helpers.

Shift endpoints are instants, not wall-clock strings. Callers must resolve
ambiguous/nonexistent local times using the venue timezone before this layer.
"""
from datetime import datetime, timezone


def shift_duration_minutes(start: datetime, end: datetime) -> int:
    """Return elapsed whole minutes for a shift, including overnight shifts.

    Both endpoints must be timezone-aware and minute-aligned. Comparing UTC
    instants makes DST transitions reflect elapsed time rather than wall time.
    """
    for name, value in (("start", start), ("end", end)):
        if not isinstance(value, datetime):
            raise TypeError(f"{name} must be a datetime")
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(f"{name} must be timezone-aware")
        if value.second or value.microsecond:
            raise ValueError(f"{name} must be aligned to a whole minute")

    elapsed = end.astimezone(timezone.utc) - start.astimezone(timezone.utc)
    seconds = elapsed.total_seconds()
    if seconds <= 0:
        raise ValueError("end must be later than start")
    return int(seconds // 60)
