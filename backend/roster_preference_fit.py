"""Advisory fit of roster shifts against accepted staff preferred windows.

A preference is not a contractual availability constraint and never blocks
publication. Only accepted preferences are considered; pending requests are
excluded until reviewed. Callers must provide trusted, venue-scoped records.
"""
from datetime import datetime, timezone


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def preferred_window_warnings(*, venue_id, shifts, requests):
    """Flag shifts not wholly contained in any accepted preferred window.

    Returns deterministic advisory warnings. A shift may fit any one accepted
    preference window for that worker. No score, ranking, penalty, or automatic
    roster decision is produced.
    """
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    scoped_shifts = []
    seen = set()
    for shift in shifts:
        if shift.get("venue_id") != venue_id:
            continue
        shift_id, staff_id = shift.get("shift_id"), shift.get("staff_id")
        if not isinstance(shift_id, str) or not shift_id.strip() or shift_id in seen:
            raise ValueError("unique shift_id required")
        if not isinstance(staff_id, str) or not staff_id.strip():
            raise ValueError("staff_id required")
        start = _utc(shift.get("starts_at"), "shift starts_at")
        end = _utc(shift.get("ends_at"), "shift ends_at")
        if end <= start:
            raise ValueError("shift interval must be positive")
        seen.add(shift_id)
        scoped_shifts.append((shift_id, staff_id, start, end))

    preferences = {}
    for request in requests:
        if request.get("venue_id") != venue_id:
            continue
        if request.get("kind") not in ("unavailable", "preferred"):
            raise ValueError("unsupported availability kind")
        if request.get("status") not in ("pending", "accepted", "declined", "withdrawn"):
            raise ValueError("unsupported availability status")
        if request.get("kind") != "preferred" or request.get("status") != "accepted":
            continue
        staff_id = request.get("staff_id")
        request_id = request.get("request_id")
        if not isinstance(staff_id, str) or not staff_id.strip():
            raise ValueError("preference staff_id required")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("preference request_id required")
        start = _utc(request.get("starts_at"), "preference starts_at")
        end = _utc(request.get("ends_at"), "preference ends_at")
        if end <= start:
            raise ValueError("preference interval must be positive")
        preferences.setdefault(staff_id, []).append((request_id, start, end))

    warnings = []
    for shift_id, staff_id, start, end in scoped_shifts:
        windows = preferences.get(staff_id, [])
        if windows and not any(window_start <= start and end <= window_end
                               for _, window_start, window_end in windows):
            warnings.append({"shift_id": shift_id, "staff_id": staff_id,
                             "reason": "outside_accepted_preferred_window"})
    return {"venue_id": venue_id, "warnings": sorted(warnings, key=lambda x: x["shift_id"]),
            "advisory_only": True, "publication_blocked": False}
