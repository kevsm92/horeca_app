"""Privacy-minimal employee self-read for kiosk attendance correction requests.

This is a projection over trusted domain records, not an attendance ledger.
It never applies a proposed timestamp to the source event.
"""
from datetime import datetime, timezone

_FIELDS = (
    "request_id", "shift_id", "event_id", "requested_occurred_at",
    "submitted_at", "status", "decided_at", "decision_note", "withdrawn_at",
)


def _utc_iso(value, field):
    if value is None:
        return None
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(field + " must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()


def employee_break_correction_requests(*, principal, requests, limit=50):
    """Return bounded, newest-first correction history for the authenticated employee."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    employee_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(employee_id, str) or not employee_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100")

    own = []
    for request in requests:
        if request.venue_id != venue_id or request.employee_id != employee_id:
            continue
        if request.status not in {"PENDING", "APPROVED", "REJECTED", "WITHDRAWN"}:
            raise ValueError("unsupported correction request status")
        submitted = _utc_iso(request.submitted_at, "submitted_at")
        requested = _utc_iso(request.requested_occurred_at, "requested_occurred_at")
        decided = _utc_iso(request.decided_at, "decided_at")
        withdrawn = _utc_iso(request.withdrawn_at, "withdrawn_at")
        own.append((request.submitted_at.astimezone(timezone.utc), {
            "request_id": request.request_id,
            "shift_id": request.shift_id,
            "event_id": request.event_id,
            "requested_occurred_at": requested,
            "submitted_at": submitted,
            "status": request.status,
            "decided_at": decided,
            "decision_note": request.decision_note,
            "withdrawn_at": withdrawn,
        }))
    own.sort(key=lambda item: (item[0], item[1]["request_id"]), reverse=True)
    return {
        "requests": [item[1] for item in own[:limit]],
        "data_scope": "own_break_correction_requests_only",
        "semantics": "proposal_does_not_change_attendance_event",
    }
