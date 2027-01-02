"""Employee self-read of attendance-correction requests.

Returns only the authenticated employee's own request status and proposal
metadata. It never exposes manager notes, reviewer identity, device metadata,
or another employee's records. This is a pure projection, not an HTTP route.
"""
from datetime import datetime, timezone

_STATUSES = {"pending_review", "approved", "rejected", "withdrawn"}
_EVENT_TYPES = {"clock_in", "clock_out", "break_start", "break_end"}
_REASON_CODES = {
    "MISSED_PUNCH", "TIME_CAPTURE_ERROR", "BREAK_CAPTURE_ERROR",
    "OTHER_RECORD_ERROR",
}


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def employee_attendance_correction_read(
    *, principal, requests, start_at, end_at, generated_at, limit=100
):
    """Project a bounded request history using server-resolved principal scope."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("limit must be an integer between 1 and 200")

    start = _utc(start_at, "start_at")
    end = _utc(end_at, "end_at")
    generated = _utc(generated_at, "generated_at")
    if end <= start or (end - start).total_seconds() > 93 * 86400:
        raise ValueError("request window must be positive and at most 93 days")

    seen = set()
    own = []
    for row in requests:
        if not isinstance(row, dict):
            raise ValueError("correction request must be a mapping")
        # Do not expose or validate foreign-tenant rows beyond their scope keys.
        if row.get("venue_id") != venue_id or row.get("staff_id") != staff_id:
            continue
        request_id = row.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip() or request_id in seen:
            raise ValueError("missing or duplicate correction request id")
        seen.add(request_id)
        if row.get("status") not in _STATUSES:
            raise ValueError("unsupported correction request status")
        if row.get("source_event_type") not in _EVENT_TYPES:
            raise ValueError("unsupported source attendance event type")
        if row.get("reason_code") not in _REASON_CODES:
            raise ValueError("unsupported correction reason code")
        if type(row.get("revision")) is not int or row["revision"] < 1:
            raise ValueError("invalid correction request revision")
        submitted = _utc(row.get("submitted_at"), "submitted_at")
        proposed = _utc(row.get("proposed_occurred_at"), "proposed_occurred_at")
        if start <= submitted <= end:
            own.append({
                "request_id": request_id,
                "source_event_type": row["source_event_type"],
                "proposed_occurred_at": proposed.isoformat(),
                "reason_code": row["reason_code"],
                "status": row["status"],
                "submitted_at": submitted.isoformat(),
                "revision": row["revision"],
            })

    own.sort(key=lambda item: (item["submitted_at"], item["request_id"]), reverse=True)
    return {
        "requests": own[:limit],
        "window": {"start_at": start.isoformat(), "end_at": end.isoformat()},
        "generated_at": generated.isoformat(),
        "data_scope": "own_attendance_correction_requests_only",
        "semantics": "read_only; proposals never modify original attendance events",
    }
