"""Manager-only offline minimum scheduled staffing gaps; never evidence of presence."""
from datetime import datetime, timedelta, timezone

def minimum_station_coverage(*, principal, shifts, window_start, window_end, minimums):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (window_start, window_end)):
        raise ValueError("aware window required")
    start, end = window_start.astimezone(timezone.utc), window_end.astimezone(timezone.utc)
    if not start < end or end - start > timedelta(days=7):
        raise ValueError("invalid window")
    if not isinstance(minimums, dict) or any(not isinstance(k, str) or not k.strip() or type(v) is not int or not 1 <= v <= 100 for k, v in minimums.items()):
        raise ValueError("invalid station minimum")
    events = {station: [(start, 0), (end, 0)] for station in minimums}
    seen = set()
    for shift in shifts:
        if shift["venue_id"] != venue:
            continue
        ident = shift["id"]
        if not isinstance(ident, str) or not ident or ident in seen:
            raise ValueError("invalid or duplicate shift")
        seen.add(ident)
        a, b = shift["start_utc"], shift["end_utc"]
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (a, b)):
            raise ValueError("aware shift required")
        a, b = a.astimezone(timezone.utc), b.astimezone(timezone.utc)
        if a >= b:
            raise ValueError("invalid shift")
        if shift["station"] in events and a < end and b > start:
            events[shift["station"]].extend([(max(start, a), 1), (min(end, b), -1)])
    rows = []
    for station, points in sorted(events.items()):
        count, previous, gaps = 0, start, []
        for instant, delta in sorted(points, key=lambda p: (p[0], p[1])):
            if instant > previous and count < minimums[station]:
                if gaps and gaps[-1]["end"] == previous.isoformat() and gaps[-1]["scheduled"] == count:
                    gaps[-1]["end"] = instant.isoformat()
                else:
                    gaps.append({"start": previous.isoformat(), "end": instant.isoformat(), "scheduled": count, "required": minimums[station]})
            count += delta
            previous = instant
        rows.append({"station": station, "minimum_scheduled": minimums[station], "shortfalls": gaps})
    return {"venue_id": venue, "source": "scheduled_shifts_only", "actual_presence": "unknown", "stations": rows}
