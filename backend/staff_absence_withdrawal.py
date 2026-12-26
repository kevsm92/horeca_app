"""Employee withdrawal of a pending absence request; pure domain transition.

Withdrawal is a new revision and attributed event, not deletion. Persistence
must atomically write both outputs and enforce event-id uniqueness. No HTTP
route, notification, payroll effect, or roster mutation is performed here.
"""
from datetime import date, timezone


def withdraw_absence_request(*, principal, request, expected_revision,
                             event_id, occurred_at):
    """Withdraw one's own pending request with venue and revision guards."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not all(isinstance(value, str) and value.strip()
               for value in (venue_id, staff_id, actor_id)):
        raise PermissionError("trusted employee identity required")
    if not isinstance(request, dict) or request.get("venue_id") != venue_id:
        raise PermissionError("absence request belongs to another venue")
    if request.get("staff_id") != staff_id:
        raise PermissionError("employees may withdraw only their own request")
    if request.get("status") != "pending_review":
        raise ValueError("only pending absence requests may be withdrawn")
    revision = request.get("revision")
    if (type(expected_revision) is not int or expected_revision < 1
            or type(revision) is not int or revision != expected_revision):
        raise ValueError("absence request revision conflict")
    request_id = request.get("request_id")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("absence request identity required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("timezone-aware server timestamp required")

    start_raw, end_raw = request.get("start_date"), request.get("end_date")
    try:
        start, end = date.fromisoformat(start_raw), date.fromisoformat(end_raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("absence dates must be ISO-8601 calendar dates") from exc
    if start.isoformat() != start_raw or end.isoformat() != end_raw or start > end:
        raise ValueError("absence date interval is invalid")

    occurred = occurred_at.astimezone(timezone.utc).isoformat()
    updated = {
        "request_id": request_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "status": "withdrawn",
        "revision": revision + 1,
        "withdrawn_by": actor_id,
        "withdrawn_at_utc": occurred,
    }
    event = {
        "event_id": event_id,
        "request_id": request_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "action": "withdrawn",
        "actor_id": actor_id,
        "occurred_at_utc": occurred,
        "revision": revision + 1,
    }
    return updated, event
