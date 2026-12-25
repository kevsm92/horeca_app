""""Privacy-minimal employee absence request submission (domain-only).

Submission records dates and workflow provenance only. It deliberately accepts
no diagnosis, symptoms, certificate, or free-text reason. Persistence and HTTP
exposure remain separate, security-gated integration work.
"""
from datetime import date, timezone


def submit_absence_request(*, principal, venue_id, staff_id, request_id,
                           event_id, start_date, end_date, occurred_at):
    """Return a pending request and attributed event for atomic persistence."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(venue_id, str) or not venue_id.strip() or venue_id != getattr(principal, "venue_id", None):
        raise PermissionError("trusted venue scope required")
    if not isinstance(staff_id, str) or not staff_id.strip() or staff_id != getattr(principal, "staff_id", None):
        raise PermissionError("employees may submit only their own absence request")
    if not isinstance(getattr(principal, "actor_id", None), str) or not principal.actor_id.strip():
        raise PermissionError("authenticated actor identity required")
    for value, name in ((request_id, "request id"), (event_id, "event id")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} required")
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except (TypeError, ValueError) as exc:
        raise ValueError("absence dates must be ISO-8601 calendar dates") from exc
    if start.isoformat() != start_date or end.isoformat() != end_date or start > end:
        raise ValueError("absence date interval is invalid")
    if (end - start).days > 366:
        raise ValueError("absence interval exceeds 367 calendar days")
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("timezone-aware server timestamp required")
    request = {
        "request_id": request_id, "venue_id": venue_id, "staff_id": staff_id,
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "status": "pending_review", "revision": 1,
    }
    event = {
        "event_id": event_id, "request_id": request_id,
        "venue_id": venue_id, "staff_id": staff_id,
        "action": "submitted", "actor_id": principal.actor_id,
        "occurred_at_utc": occurred_at.astimezone(timezone.utc).isoformat(),
        "revision": 1,
    }
    return request, event
