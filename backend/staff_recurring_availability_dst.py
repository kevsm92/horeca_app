"""Fail-closed DST resolution for recurring staff availability previews.

This read-only helper accepts only persisted preference identity and revision
metadata that can be safely traced back to a specific employee declaration.
"""
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _resolve_boundary(local_value, zone):
    """Return (status, aware local datetime or None) for one wall-clock value."""
    candidates = {}
    for fold in (0, 1):
        attached = local_value.replace(tzinfo=zone, fold=fold)
        instant = attached.astimezone(timezone.utc)
        round_trip = instant.astimezone(zone)
        if round_trip.replace(tzinfo=None) == local_value:
            candidates[instant] = round_trip
    if not candidates:
        return "nonexistent", None
    if len(candidates) > 1:
        return "ambiguous", None
    return "unique", next(iter(candidates.values()))


def resolve_preference_occurrence(template, occurrence_date):
    """Resolve both boundaries, or return an unresolved annotation with no interval."""
    if not isinstance(occurrence_date, date) or isinstance(occurrence_date, datetime):
        raise ValueError("occurrence_date must be a calendar date")
    if not isinstance(template, dict):
        raise ValueError("template must be a mapping")
    try:
        weekday = template["weekday"]
        start = time.fromisoformat(template["local_start"])
        end = time.fromisoformat(template["local_end"])
        zone_name = template["timezone"]
        starts_on = date.fromisoformat(template["starts_on"])
        ends_raw = template.get("ends_on")
        ends_on = date.fromisoformat(ends_raw) if ends_raw else None
        zone = ZoneInfo(zone_name)
        preference_id = template["preference_id"]
        revision = template["revision"]
    except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError):
        raise ValueError("invalid recurring preference template") from None
    if not isinstance(preference_id, str) or not preference_id.strip():
        raise ValueError("invalid preference identity")
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")
    if type(weekday) is not int or weekday not in range(7):
        raise ValueError("invalid weekday")
    if start.tzinfo is not None or end.tzinfo is not None or end <= start:
        raise ValueError("invalid local wall-clock interval")
    if template.get("status") != "active" or occurrence_date.weekday() != weekday:
        return None
    if occurrence_date < starts_on or (ends_on is not None and occurrence_date > ends_on):
        return None

    local_start = datetime.combine(occurrence_date, start)
    local_end = datetime.combine(occurrence_date, end)
    start_status, start_value = _resolve_boundary(local_start, zone)
    end_status, end_value = _resolve_boundary(local_end, zone)
    result = {
        "preference_id": preference_id.strip(), "revision": revision,
        "occurrence_date": occurrence_date.isoformat(), "timezone": zone_name,
        "state": "preference_unresolved", "reason": None,
        "start": None, "end": None,
    }
    for status in (start_status, end_status):
        if status != "unique":
            result["reason"] = "dst_gap" if status == "nonexistent" else "dst_fold_requires_review"
            return result
    if end_value.astimezone(timezone.utc) <= start_value.astimezone(timezone.utc):
        result["reason"] = "resolved_interval_not_positive"
        return result
    result.update({
        "state": "preference_resolved",
        "start": {"local": start_value.isoformat(), "utc": start_value.astimezone(timezone.utc).isoformat()},
        "end": {"local": end_value.isoformat(), "utc": end_value.astimezone(timezone.utc).isoformat()},
    })
    return result
