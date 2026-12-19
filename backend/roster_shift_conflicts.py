"""Pure scheduled-shift conflict guard; authorization and persistence belong to callers."""
from datetime import datetime, timedelta, timezone


def _instant(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timezone offset required")
    return parsed.astimezone(timezone.utc)


def overlapping_shift_ids(candidate: dict, existing: list[dict]) -> list[str]:
    """Find same-staff overlaps using half-open intervals; reject mixed-venue inputs.

    The caller MUST derive venue from an authenticated session and enforce
    manager RBAC, transaction locks and revision checks before saving.
    """
    venue, person = candidate["venue_id"], candidate["staff_id"]
    if not isinstance(venue, str) or not venue or not isinstance(person, str) or not person:
        raise ValueError("venue_id and staff_id required")
    start, end = _instant(candidate["start_at"]), _instant(candidate["end_at"])
    if end <= start or end - start > timedelta(hours=24):
        raise ValueError("shift duration must be positive and at most 24 hours")
    conflicts = []
    for shift in existing:
        if shift["venue_id"] != venue:
            raise ValueError("cross-venue roster input rejected")
        if shift["staff_id"] != person or shift.get("id") == candidate.get("id"):
            continue
        other_start, other_end = _instant(shift["start_at"]), _instant(shift["end_at"])
        if other_end <= other_start:
            raise ValueError("invalid existing shift interval")
        if start < other_end and other_start < end:
            conflicts.append(str(shift["id"]))
    return conflicts
