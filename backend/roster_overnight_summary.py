"""Offline manager-only summary of scheduled shifts crossing Brussels local midnight.

This is a planning aid, not attendance or a working-time compliance verdict.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BRUSSELS = ZoneInfo("Europe/Brussels")


def overnight_shift_summary(*, principal, shifts):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    seen, counts = set(), {}
    for shift in shifts:
        if shift["venue_id"] != venue:
            continue
        sid, station = shift["id"], shift["station"]
        if not isinstance(sid, str) or not sid or sid in seen:
            raise ValueError("invalid or duplicate shift ID")
        seen.add(sid)
        if not isinstance(station, str) or not station.strip():
            raise ValueError("invalid station")
        start, end = shift["start_utc"], shift["end_utc"]
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, end)):
            raise ValueError("timezone-aware shift timestamps required")
        start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        if start >= end:
            raise ValueError("invalid shift interval")
        if start.astimezone(BRUSSELS).date() != end.astimezone(BRUSSELS).date():
            counts[station] = counts.get(station, 0) + 1
    return {"venue_id": venue, "source": "scheduled_shifts_only", "actual_presence": "unknown",
            "overnight_scheduled_shifts": sum(counts.values()),
            "stations": [{"station": station, "overnight_scheduled_shifts": count}
                         for station, count in sorted(counts.items())]}
