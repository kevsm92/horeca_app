"""Pure scheduling guard for explicit staff unavailability.

This helper is an additive constraint, not proof that a worker is available:
absence of a matching unavailable window means "no recorded conflict", not
"availability confirmed". Callers must query windows using trusted,
venue-scoped storage and enforce manager authorization before roster writes.

Intervals are half-open [start, end), so adjacent shifts do not conflict.
Malformed in-scope records fail closed. Foreign-venue/worker rows are ignored.

Doctests (run: python backend/staff_availability_policy.py):

>>> from datetime import datetime, timezone, timedelta
>>> start = datetime(2026, 12, 31, 10, tzinfo=timezone.utc)
>>> end = start + timedelta(hours=4)
>>> windows = [{"id": "u1", "venue_id": "v1", "staff_id": "s1",
...             "status": "unavailable",
...             "start_at": "2026-12-31T12:00:00+00:00",
...             "end_at": "2026-12-31T13:00:00+00:00"}]
>>> unavailable_conflicts(venue_id="v1", staff_id="s1",
...                       shift_start=start, shift_end=end, windows=windows)
('u1',)
>>> unavailable_conflicts(venue_id="v2", staff_id="s1",
...                       shift_start=start, shift_end=end, windows=windows)
()
"""
from datetime import datetime, timezone


def _instant(value, field):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"invalid {field}") from None
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be a timezone-aware datetime")
    return value.astimezone(timezone.utc)


def unavailable_conflicts(*, venue_id, staff_id, shift_start, shift_end, windows):
    """Return IDs of overlapping unavailable windows for this venue and worker."""
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise ValueError("staff_id required")
    start = _instant(shift_start, "shift_start")
    end = _instant(shift_end, "shift_end")
    if end <= start:
        raise ValueError("shift_end must be after shift_start")
    if not isinstance(windows, (list, tuple)):
        raise ValueError("windows must be a list or tuple")

    conflicts = []
    for window in windows:
        if not isinstance(window, dict):
            raise ValueError("availability window must be an object")
        if window.get("venue_id") != venue_id or window.get("staff_id") != staff_id:
            continue
        status = window.get("status")
        if status not in ("available", "unavailable"):
            raise ValueError("unknown availability status")
        if status != "unavailable":
            continue
        window_id = window.get("id")
        if not isinstance(window_id, str) or not window_id.strip():
            raise ValueError("availability window id required")
        window_start = _instant(window.get("start_at"), "window start_at")
        window_end = _instant(window.get("end_at"), "window end_at")
        if window_end <= window_start:
            raise ValueError("availability window end_at must be after start_at")
        if start < window_end and window_start < end:
            conflicts.append(window_id)
    return tuple(sorted(set(conflicts)))


if __name__ == "__main__":
    import doctest
    result = doctest.testmod()
    raise SystemExit(0 if result.failed == 0 else 1)
