"""Employee-owned availability decision timeline; domain-only, no HTTP exposure.

Only audit events for requests already proven to belong to the authenticated
employee and venue are projected. Actor identifiers and internal metadata are
deliberately omitted from the employee-facing view.
"""
from datetime import datetime, timezone

_FIELDS = frozenset({
    "event_id", "request_id", "action", "from_status", "to_status",
    "request_revision", "occurred_at_utc",
})


def employee_availability_timeline(*, principal, venue_id, staff_id,
                                   availability_requests, audit_events):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not venue_id or venue_id != getattr(principal, "venue_id", None):
        raise PermissionError("venue scope mismatch")
    if not staff_id or staff_id != getattr(principal, "staff_id", None):
        raise PermissionError("self-service identity mismatch")
    if not isinstance(availability_requests, (list, tuple)) or not isinstance(audit_events, (list, tuple)):
        raise ValueError("availability requests and audit events must be sequences")

    owned_ids = set()
    for request in availability_requests:
        if not isinstance(request, dict):
            raise ValueError("invalid availability request")
        if request.get("venue_id") != venue_id or request.get("staff_id") != staff_id:
            continue
        request_id = request.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("owned request requires a stable identifier")
        owned_ids.add(request_id)

    projected = []
    seen = set()
    for event in audit_events:
        if not isinstance(event, dict):
            raise ValueError("invalid availability audit event")
        # A request ID alone is insufficient: tenant scope must also match.
        if event.get("venue_id") != venue_id or event.get("request_id") not in owned_ids:
            continue
        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not event_id.strip() or event_id in seen:
            raise ValueError("duplicate or invalid audit event identifier")
        action = event.get("action")
        if action not in ("submitted", "accepted", "declined", "withdrawn"):
            raise ValueError("unsupported availability audit action")
        revision = event.get("request_revision")
        if type(revision) is not int or revision < 1:
            raise ValueError("invalid audit request revision")
        timestamp = event.get("occurred_at_utc")
        if not isinstance(timestamp, str):
            raise ValueError("audit timestamp must be ISO-8601")
        try:
            instant = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("audit timestamp must be ISO-8601") from None
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("audit timestamp must include a timezone")
        seen.add(event_id)
        projected.append((instant.astimezone(timezone.utc), {
            key: event[key] for key in _FIELDS if key in event
        }))

    projected.sort(key=lambda item: (item[0], item[1]["event_id"]))
    return {
        "venue_id": venue_id,
        "staff_id": staff_id,
        "events": [item[1] for item in projected],
        "data_scope": "own_availability_audit_only",
    }
