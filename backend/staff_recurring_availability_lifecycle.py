"""Revision-checked withdrawal of an employee's recurring availability preference."""
from datetime import datetime, timezone


def withdraw_weekly_preference(*, principal, current, expected_revision,
                               event_id, recorded_at):
    """Return a withdrawn revision and audit event; do not mutate current."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    employee_id = getattr(principal, "staff_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not all(isinstance(value, str) and value.strip()
               for value in (venue_id, employee_id, actor_id)):
        raise PermissionError("trusted venue, employee and actor identity required")
    if not isinstance(current, dict):
        raise ValueError("current preference required")
    if current.get("venue_id") != venue_id or current.get("employee_id") != employee_id:
        raise PermissionError("preference does not belong to authenticated employee")
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("expected_revision must be a positive integer")
    if type(current.get("revision")) is not int or current["revision"] != expected_revision:
        raise ValueError("preference revision conflict")
    if current.get("status") != "active":
        raise ValueError("only active preferences can be withdrawn")
    preference_id = current.get("preference_id")
    if not isinstance(preference_id, str) or not preference_id.strip():
        raise ValueError("stable preference_id required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event_id required")
    if (not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None
            or recorded_at.utcoffset() is None):
        raise ValueError("recorded_at must be timezone-aware")

    revision = expected_revision + 1
    updated = dict(current)
    updated.update({"status": "withdrawn", "revision": revision})
    event = {
        "event_id": event_id.strip(), "preference_id": preference_id,
        "venue_id": venue_id, "employee_id": employee_id,
        "action": "withdrawn", "actor_id": actor_id,
        "recorded_at_utc": recorded_at.astimezone(timezone.utc).isoformat(),
        "revision": revision,
    }
    return updated, event
