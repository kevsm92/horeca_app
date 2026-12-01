"""Pure Python weekly roster projection for fictional, venue-scoped shift records.

Domain adapter only: not an HTTP endpoint or attendance system.
"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def project_week(shifts, *, venue_id, monday, venue_timezone):
    """Project shifts intersecting the venue-local Monday-to-Monday window.

    HTTP callers must authenticate and authorize managers and derive venue_id
    from their trusted server session, never a browser-provided venue selector.
    """
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("venue_id required")
    if monday.weekday() != 0:
        raise ValueError("week start must be Monday")
    zone = ZoneInfo(venue_timezone)
    start = datetime.combine(monday, datetime.min.time(), zone)
    end = datetime.combine(monday + timedelta(days=7), datetime.min.time(), zone)
    start_utc, end_utc = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    result = []
    for shift in shifts:
        if shift["venue_id"] != venue_id:
            continue
        begins, finishes = shift["starts_at"], shift["ends_at"]
        if begins.tzinfo is None or finishes.tzinfo is None or finishes <= begins:
            raise ValueError("shift timestamps must be aware and ordered")
        if begins.astimezone(timezone.utc) < end_utc and finishes.astimezone(timezone.utc) > start_utc:
            result.append({
                "id": shift["id"], "staff_id": shift["staff_id"],
                "station": shift["station"],
                "starts_at": begins.isoformat(), "ends_at": finishes.isoformat(),
                "status": shift["status"],
                "attendance": "unknown",  # schedule does not prove presence
            })
    return {"week_start": monday.isoformat(), "timezone": venue_timezone,
            "shifts": sorted(result, key=lambda x: (x["starts_at"], x["id"]))}
