"""Pure Python weekly roster projection for fictional, venue-scoped shift records.

Domain adapter only: not an HTTP endpoint or attendance system.
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def project_week(shifts, *, venue_id, monday, venue_timezone):
    """Project shifts intersecting the venue-local Monday-to-Monday window.

    HTTP callers must authenticate and authorize managers and derive venue_id
    from their trusted server session, never a browser-provided venue selector.
    """
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    if type(monday) is not date or monday.weekday() != 0:
        raise ValueError("week start must be Monday date")
    zone = ZoneInfo(venue_timezone)
    start = datetime.combine(monday, datetime.min.time(), zone)
    end = datetime.combine(monday + timedelta(days=7), datetime.min.time(), zone)
    start_utc, end_utc = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    result = []
    seen_ids = set()
    for shift in shifts:
        if shift["venue_id"] != venue_id:
            continue
        sid = shift["id"]
        if not isinstance(sid, str) or not sid.strip() or sid in seen_ids:
            raise ValueError("duplicate or invalid venue shift id")
        seen_ids.add(sid)
        begins, finishes = shift["starts_at"], shift["ends_at"]
        if (not isinstance(begins, datetime) or not isinstance(finishes, datetime)
                or begins.tzinfo is None or finishes.tzinfo is None
                or begins.utcoffset() is None or finishes.utcoffset() is None):
            raise ValueError("shift timestamps must be aware")
        begins_utc, finishes_utc = begins.astimezone(timezone.utc), finishes.astimezone(timezone.utc)
        if finishes_utc <= begins_utc:
            raise ValueError("shift timestamps must be ordered")
        if begins_utc < end_utc and finishes_utc > start_utc:
            result.append((begins_utc, {
                "id": sid, "staff_id": shift["staff_id"],
                "station": shift["station"],
                "starts_at": begins.isoformat(), "ends_at": finishes.isoformat(),
                "status": shift["status"],
                "attendance": "unknown",  # schedule does not prove presence
            }))
    return {"week_start": monday.isoformat(), "timezone": venue_timezone,
            "shifts": [row for _, row in sorted(result, key=lambda x: (x[0], x[1]["id"]))]}
