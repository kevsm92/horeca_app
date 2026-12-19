"""Manager-only offline scheduled peak station coverage (not actual attendance)."""
from datetime import datetime, timezone, timedelta


def scheduled_station_peaks(*, principal, shifts, window_start, window_end):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    for t in (window_start, window_end):
        if not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None:
            raise ValueError("aware window required")
    start, end = window_start.astimezone(timezone.utc), window_end.astimezone(timezone.utc)
    if not start < end or end - start > timedelta(days=7):
        raise ValueError("window must be positive and at most seven days")
    events, seen = {}, set()
    for s in shifts:
        if s["venue_id"] != venue:
            continue
        identifier, station = s["id"], s["station"]
        if not isinstance(identifier, str) or not identifier or identifier in seen:
            raise ValueError("duplicate or invalid shift ID")
        seen.add(identifier)
        if not isinstance(station, str) or not station.strip():
            raise ValueError("invalid station")
        a, b = s["start_utc"], s["end_utc"]
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (a, b)):
            raise ValueError("aware shifts required")
        a, b = a.astimezone(timezone.utc), b.astimezone(timezone.utc)
        if a >= b:
            raise ValueError("invalid shift interval")
        if a < end and b > start:
            events.setdefault(station, []).extend(((max(a, start), 1), (min(b, end), -1)))
    rows = []
    for station, points in sorted(events.items()):
        count = peak = 0
        for _, delta in sorted(points, key=lambda item: (item[0], item[1])):
            count += delta
            peak = max(peak, count)
        rows.append({"station": station, "peak_scheduled_shifts": peak})
    return {"venue_id": venue, "source": "scheduled_shifts_only", "actual_presence": "unknown",
            "window_start": start.isoformat(), "window_end": end.isoformat(), "stations": rows}
