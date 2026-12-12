"""Offline weekly roster projection. HTTP authentication and kiosk attestation are external gates."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BRUSSELS = ZoneInfo("Europe/Brussels")

def instant(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timezone-aware datetime required")
    return value.astimezone(timezone.utc)

def weekly_snapshot(*, venue_id, week_start, as_of, shifts, punches):
    """Call only after manager RBAC; venue_id must come from the trusted session."""
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("venue required")
    if not isinstance(week_start, date) or isinstance(week_start, datetime) or week_start.weekday() != 0:
        raise ValueError("week_start must be a Monday date")
    cutoff = instant(as_of)
    selected = []
    for shift in shifts:
        if shift["venue_id"] != venue_id:
            continue
        start, end = instant(shift["starts_at"]), instant(shift["ends_at"])
        if end <= start:
            raise ValueError("shift end must follow start")
        local_day = start.astimezone(BRUSSELS).date()
        if week_start <= local_day < week_start + timedelta(days=7):
            selected.append((start, shift))
    relevant = {shift["shift_id"] for _, shift in selected}
    events = {}
    for punch in punches:
        if punch["venue_id"] != venue_id or punch["shift_id"] not in relevant:
            continue
        when = instant(punch["occurred_at"])
        if punch["kind"] not in ("in", "out"):
            raise ValueError("unknown punch kind")
        if when > cutoff:
            continue
        key = punch["shift_id"]
        if key not in events or (when, str(punch["event_id"])) > events[key][:2]:
            events[key] = (when, str(punch["event_id"]), punch["kind"])
    rows = []
    for _, shift in sorted(selected, key=lambda pair: (pair[0], str(pair[1]["shift_id"]))):
        event = events.get(shift["shift_id"])
        rows.append({
            "shift_id": shift["shift_id"], "staff_id": shift["staff_id"],
            "station_id": shift["station_id"],
            "starts_at": shift["starts_at"].isoformat(),
            "ends_at": shift["ends_at"].isoformat(),
            "scheduled": True, "clocked_in": event is not None and event[2] == "in",
            "presence_source": "punch" if event else "none",
        })
    return {"venue_id": venue_id, "week_start": week_start.isoformat(),
            "as_of": as_of.isoformat(), "shifts": rows}
