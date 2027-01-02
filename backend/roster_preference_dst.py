"""Conservative DST classification for recurring staff preference occurrences."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def classify_local_occurrence(local_value, timezone_name):
    """Classify a naive local wall time without guessing through DST gaps/folds.

    Returns a UTC instant only when the wall time maps to exactly one instant.
    Ambiguous/nonexistent times remain unresolved for manager review.
    """
    if not isinstance(local_value, datetime) or local_value.tzinfo is not None:
        raise ValueError("local_value must be a naive local datetime")
    if not isinstance(timezone_name, str) or not timezone_name.strip():
        raise ValueError("IANA timezone required")
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("unknown IANA timezone") from None

    candidates = {}
    for fold in (0, 1):
        aware = local_value.replace(tzinfo=zone, fold=fold)
        instant = aware.astimezone(timezone.utc)
        round_trip = instant.astimezone(zone).replace(tzinfo=None)
        if round_trip == local_value:
            candidates[instant] = aware.utcoffset()

    if not candidates:
        return {"status": "preference_unresolved", "reason": "dst_gap", "instant": None}
    if len(candidates) > 1:
        return {"status": "preference_unresolved", "reason": "dst_fold", "instant": None}
    instant = next(iter(candidates))
    return {"status": "preference_clear", "reason": None, "instant": instant.isoformat()}
