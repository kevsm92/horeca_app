"""Date-level applicability for recurring weekly staff preferences.

This deliberately returns local wall-clock values only. DST resolution and
roster conflict decisions belong to a separately authorized preview layer.
"""
from datetime import date, datetime, time


def preference_for_date(template, occurrence_date):
    """Return a minimal advisory occurrence, or None when not applicable."""
    if not isinstance(occurrence_date, date) or isinstance(occurrence_date, datetime):
        raise ValueError("occurrence_date must be a calendar date")
    if not isinstance(template, dict):
        raise ValueError("template must be a mapping")
    try:
        weekday = template["weekday"]
        starts_on = date.fromisoformat(template["starts_on"])
        ends_on_raw = template.get("ends_on")
        ends_on = date.fromisoformat(ends_on_raw) if ends_on_raw else None
        local_start = time.fromisoformat(template["local_start"])
        local_end = time.fromisoformat(template["local_end"])
        timezone_name = template["timezone"]
    except (KeyError, TypeError, ValueError):
        raise ValueError("invalid recurring preference template") from None
    if type(weekday) is not int or weekday not in range(7):
        raise ValueError("invalid weekday")
    if local_start.tzinfo is not None or local_end.tzinfo is not None or local_end <= local_start:
        raise ValueError("invalid local wall-clock interval")
    if not isinstance(timezone_name, str) or not timezone_name.strip():
        raise ValueError("timezone required")
    if occurrence_date.weekday() != weekday or occurrence_date < starts_on:
        return None
    if ends_on is not None and occurrence_date > ends_on:
        return None
    if template.get("status") != "active":
        return None
    return {
        "preference_id": template.get("preference_id"),
        "revision": template.get("revision"),
        "occurrence_date": occurrence_date.isoformat(),
        "local_start": local_start.isoformat(timespec="minutes"),
        "local_end": local_end.isoformat(timespec="minutes"),
        "timezone": timezone_name,
        "meaning": "advisory_preference_not_availability_guarantee",
        "instant_resolution": "deferred_dst_policy_required",
    }
