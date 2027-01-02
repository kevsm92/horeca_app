"""Offline manager station handoff gaps from scheduled shifts only; not attendance."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def station_handoff_gaps(*, principal, shifts, monday, tz_name="Europe/Brussels"):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(monday, date) or isinstance(monday, datetime) or monday.weekday() != 0:
        raise ValueError("Monday date required")
    tz = ZoneInfo(tz_name)
    begin = datetime.combine(monday, datetime.min.time(), tzinfo=tz).astimezone(timezone.utc)
    end = datetime.combine(monday + timedelta(days=7), datetime.min.time(), tzinfo=tz).astimezone(timezone.utc)
    grouped, seen = {}, set()
    for shift in shifts:
        if shift["venue_id"] != venue:
            continue
        start, finish = shift["start_utc"], shift["end_utc"]
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, finish)):
            raise ValueError("aware shift times required")
        start, finish = start.astimezone(timezone.utc), finish.astimezone(timezone.utc)
        if finish <= start:
            raise ValueError("invalid shift interval")
        if finish <= begin or start >= end:
            continue
        if shift["id"] in seen:
            raise ValueError("duplicate shift ID")
        seen.add(shift["id"])
        station = shift["station"]
        if not isinstance(station, str) or not station.strip():
            raise ValueError("station required")
        grouped.setdefault(station, []).append((max(start, begin), min(finish, end)))
    gaps = []
    for station, intervals in sorted(grouped.items()):
        intervals.sort()
        covered_until = intervals[0][1]
        for start, finish in intervals[1:]:
            if start > covered_until:
                gaps.append({"station": station, "start_utc": covered_until.isoformat(),
                             "end_utc": start.isoformat(),
                             "minutes": int((start - covered_until).total_seconds() // 60)})
            covered_until = max(covered_until, finish)
    return {"venue_id": venue, "week_start": monday.isoformat(), "timezone": tz_name,
            "source": "scheduled_shifts_only", "actual_presence": "unknown",
            "coverage_outside_scheduled_span": "unknown", "gaps": gaps}
