"""Employee-declared recurring weekly availability preferences.

A preference is advisory input to roster planning, not a shift, attendance
record, contractual guarantee, or legal working-time calculation. The caller
must enforce uniqueness/idempotency and append the returned audit event in the
same transaction as the template write.
"""
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MAX_LABEL_LENGTH = 80


def create_weekly_preference(*, principal, preference_id, event_id, weekday,
                             local_start, local_end, timezone_name, starts_on,
                             ends_on, label, recorded_at):
    """Create one same-day weekly preference for the authenticated employee."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    employee_id = getattr(principal, "staff_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not all(isinstance(value, str) and value.strip()
               for value in (venue_id, employee_id, actor_id)):
        raise PermissionError("trusted venue, employee and actor identity required")
    if not isinstance(preference_id, str) or not preference_id.strip():
        raise ValueError("preference_id required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event_id required")
    if type(weekday) is not int or weekday not in range(7):
        raise ValueError("weekday must be an integer from 0 (Monday) to 6 (Sunday)")
    for value, field in ((local_start, "local_start"), (local_end, "local_end")):
        if not isinstance(value, time) or value.tzinfo is not None:
            raise ValueError(f"{field} must be a local wall-clock time without tzinfo")
    if local_end <= local_start:
        raise ValueError("weekly preference must end after it starts on the same day")
    if not isinstance(timezone_name, str) or not timezone_name.strip():
        raise ValueError("IANA timezone required")
    try:
        ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("unknown IANA timezone") from None
    if not isinstance(starts_on, date) or isinstance(starts_on, datetime):
        raise ValueError("starts_on must be a calendar date")
    if ends_on is not None and (not isinstance(ends_on, date) or isinstance(ends_on, datetime)):
        raise ValueError("ends_on must be a calendar date or None")
    if ends_on is not None and ends_on < starts_on:
        raise ValueError("ends_on cannot precede starts_on")
    if not isinstance(label, str) or len(label.strip()) > MAX_LABEL_LENGTH:
        raise ValueError("label must be text of at most 80 characters")
    if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
        raise ValueError("recorded_at must be timezone-aware")

    template = {
        "preference_id": preference_id.strip(), "venue_id": venue_id,
        "employee_id": employee_id, "weekday": weekday,
        "local_start": local_start.isoformat(timespec="minutes"),
        "local_end": local_end.isoformat(timespec="minutes"),
        "timezone": timezone_name, "starts_on": starts_on.isoformat(),
        "ends_on": ends_on.isoformat() if ends_on else None,
        "label": label.strip(), "status": "active", "revision": 1,
    }
    event = {
        "event_id": event_id.strip(), "preference_id": preference_id.strip(),
        "venue_id": venue_id, "employee_id": employee_id,
        "action": "created", "actor_id": actor_id,
        "recorded_at_utc": recorded_at.astimezone(timezone.utc).isoformat(),
        "revision": 1,
    }
    return template, event
