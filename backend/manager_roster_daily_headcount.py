"""Venue-local daily unique scheduled headcounts; offline manager projection only.

Never interpret scheduled headcount as actual attendance. HTTP integration must
load venue-scoped shifts server-side after manager authorization.
"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def daily_scheduled_headcount(shifts, *, venue_id, monday, venue_timezone="Europe/Brussels"):
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    if monday.weekday() != 0:
        raise ValueError("Monday required")
    zone = ZoneInfo(venue_timezone)
    days = [datetime.combine(monday + timedelta(days=i), datetime.min.time(), zone) for i in range(8)]
    boundaries = [d.astimezone(timezone.utc) for d in days]
    staff_by_day = [set() for _ in range(7)]
    seen_ids = set()
    for shift in shifts:
        if shift["venue_id"] != venue_id:
            continue
        start, end = shift["starts_at"], shift["ends_at"]
        if start.tzinfo is None or end.tzinfo is None or end <= start:
            raise ValueError("aware ordered shift timestamps required")
        if shift["id"] in seen_ids:
            raise ValueError("duplicate shift id")
        seen_ids.add(shift["id"])
        if not isinstance(shift["staff_id"], str) or not shift["staff_id"].strip():
            raise ValueError("staff id required")
        a, b = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        for i in range(7):
            if a < boundaries[i + 1] and b > boundaries[i]:
                staff_by_day[i].add(shift["staff_id"])
    return {"venue_id": venue_id, "week_start": monday.isoformat(),
            "timezone": venue_timezone, "source": "scheduled_shifts_only",
            "attendance": "not_measured", "days": [
                {"date": (monday + timedelta(days=i)).isoformat(), "scheduled_unique_staff": len(ids)}
                for i, ids in enumerate(staff_by_day)]}
