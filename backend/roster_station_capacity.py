"""Offline manager roster station-capacity warnings; scheduled shifts do not prove presence."""
from datetime import datetime, timezone


def station_capacity_warnings(*, principal, shifts, stations):
    """Flag configured station slot overages without publishing or persisting."""
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authentication required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    limits = {}
    for station in stations:
        if not isinstance(station, dict) or station.get("venue_id") != venue:
            raise ValueError("foreign station")
        sid, slots = station.get("id"), station.get("max_simultaneous_shifts")
        if not isinstance(sid, str) or not sid or sid in limits or type(slots) is not int or slots < 1:
            raise ValueError("invalid station capacity")
        limits[sid] = slots
    events = {sid: [] for sid in limits}
    seen = set()
    for shift in shifts:
        if not isinstance(shift, dict) or shift.get("venue_id") != venue:
            raise ValueError("foreign shift")
        sid, shift_id = shift.get("station"), shift.get("id")
        if sid not in limits or not isinstance(shift_id, str) or not shift_id or shift_id in seen:
            raise ValueError("unknown station or duplicate shift")
        seen.add(shift_id)
        start, end = shift.get("start_utc"), shift.get("end_utc")
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, end)) or end <= start:
            raise ValueError("invalid shift interval")
        events[sid].extend([(start.astimezone(timezone.utc), 1), (end.astimezone(timezone.utc), -1)])
    warnings = []
    for sid, changes in events.items():
        count = 0
        previous = None
        for instant, delta in sorted(changes, key=lambda x: (x[0], x[1])):
            if previous is not None and previous < instant and count > limits[sid]:
                warnings.append({"station": sid, "start_utc": previous.isoformat(),
                                 "end_utc": instant.isoformat(), "scheduled_shifts": count,
                                 "configured_slots": limits[sid], "status": "review_required"})
            count += delta
            previous = instant
    return {"venue_id": venue, "source": "scheduled_shifts_only", "warnings": warnings}
