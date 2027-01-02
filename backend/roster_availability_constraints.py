"""Roster preview warnings for reviewed employee availability requests.

This is advisory validation only: callers must run it against trusted,
venue-scoped records before a roster is published. Pending requests never
silently become accepted constraints; only accepted unavailability blocks.
"""
from datetime import datetime, timezone


def _instant(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def availability_conflicts(*, venue_id, shifts, requests):
    """Return deterministic blockers/warnings for shifts in one venue."""
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    scoped_shifts = []
    seen = set()
    for shift in shifts:
        if shift.get("venue_id") != venue_id:
            continue
        sid, staff = shift.get("shift_id"), shift.get("staff_id")
        if not isinstance(sid, str) or not sid.strip() or sid in seen:
            raise ValueError("unique shift_id required")
        if not isinstance(staff, str) or not staff.strip():
            raise ValueError("staff_id required")
        start = _instant(shift.get("starts_at"), "shift starts_at")
        end = _instant(shift.get("ends_at"), "shift ends_at")
        if end <= start:
            raise ValueError("shift interval must be positive")
        seen.add(sid)
        scoped_shifts.append((sid, staff, start, end))

    blockers, warnings = [], []
    for request in requests:
        if request.get("venue_id") != venue_id:
            continue
        if request.get("kind") not in ("unavailable", "preferred"):
            raise ValueError("unsupported availability kind")
        if request.get("status") not in ("pending", "accepted", "declined", "withdrawn"):
            raise ValueError("unsupported availability status")
        if request["status"] not in ("pending", "accepted") or request["kind"] != "unavailable":
            continue
        staff = request.get("staff_id")
        if not isinstance(staff, str) or not staff.strip():
            raise ValueError("availability staff_id required")
        start = _instant(request.get("starts_at"), "request starts_at")
        end = _instant(request.get("ends_at"), "request ends_at")
        if end <= start:
            raise ValueError("availability interval must be positive")
        target = blockers if request["status"] == "accepted" else warnings
        for sid, shift_staff, shift_start, shift_end in scoped_shifts:
            if shift_staff == staff and shift_start < end and start < shift_end:
                target.append({"shift_id": sid, "request_id": request.get("request_id"),
                               "staff_id": staff, "reason": "accepted_unavailability"
                               if request["status"] == "accepted" else "pending_unavailability"})
    key = lambda item: (item["shift_id"], str(item["request_id"] or ""))
    return {"venue_id": venue_id, "blockers": sorted(blockers, key=key),
            "warnings": sorted(warnings, key=key)}
