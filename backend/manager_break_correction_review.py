"""Manager-only pending break-correction queue; proposals never alter attendance facts."""
from datetime import datetime, timezone


def pending_break_correction_reviews(*, principal, requests, limit=50):
    """Project a bounded oldest-first review queue for the manager's trusted venue."""
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authentication required")
    venue_id = getattr(principal, "venue_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100")

    rows = []
    seen = set()
    for request in requests:
        if request.venue_id != venue_id or request.status != "PENDING":
            continue
        if not isinstance(request.request_id, str) or not request.request_id.strip() or request.request_id in seen:
            raise ValueError("invalid or duplicate request ID")
        seen.add(request.request_id)
        for field in ("submitted_at", "requested_occurred_at"):
            value = getattr(request, field, None)
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(field + " must be timezone-aware")
        if request.submitted_at < request.requested_occurred_at:
            raise ValueError("submission cannot precede requested event time")
        rows.append((request.submitted_at.astimezone(timezone.utc), {
            "request_id": request.request_id,
            "employee_id": request.employee_id,
            "shift_id": request.shift_id,
            "event_id": request.event_id,
            "requested_occurred_at": request.requested_occurred_at.astimezone(timezone.utc).isoformat(),
            "submitted_at": request.submitted_at.astimezone(timezone.utc).isoformat(),
            "reason": request.reason,
        }))
    rows.sort(key=lambda item: (item[0], item[1]["request_id"]))
    return {
        "requests": [item[1] for item in rows[:limit]],
        "data_scope": "pending_break_correction_requests_for_manager_venue",
        "semantics": "review_queue_only_source_attendance_events_unchanged",
    }
