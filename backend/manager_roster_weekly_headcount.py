"""Offline manager weekly unique scheduled headcount; never actual attendance."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def weekly_scheduled_headcount(*, principal, shifts, monday, venue_timezone="Europe/Brussels"):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if type(monday) is not date or monday.weekday() != 0:
        raise ValueError("Monday date required")
    zone = ZoneInfo(venue_timezone)
    start = datetime.combine(monday, datetime.min.time(), tzinfo=zone).astimezone(timezone.utc)
    end = datetime.combine(monday + timedelta(days=7), datetime.min.time(), tzinfo=zone).astimezone(timezone.utc)
    people, seen = set(), set()
    for shift in shifts:
        if shift["venue_id"] != venue:
            continue
        sid, staff = shift["id"], shift["staff_id"]
        if not isinstance(sid, str) or not sid.strip() or sid in seen or not isinstance(staff, str) or not staff.strip():
            raise ValueError("invalid or duplicate shift identifier")
        seen.add(sid)
        a, b = shift["start_utc"], shift["end_utc"]
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (a, b)):
            raise ValueError("aware timestamps required")
        a, b = a.astimezone(timezone.utc), b.astimezone(timezone.utc)
        if a >= b:
            raise ValueError("invalid interval")
        if a < end and b > start:
            people.add(staff)
    return {"venue_id": venue, "week_start": monday.isoformat(), "timezone": venue_timezone,
            "scheduled_unique_staff": len(people), "source": "scheduled_shifts_only",
            "actual_presence": "unknown", "is_live": False}
