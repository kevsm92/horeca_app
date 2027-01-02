"""Offline manager workforce snapshot. No attendance inferred from shifts."""
from datetime import datetime, timezone


def workforce_snapshot(venue_id, shifts, punches, at):
    """Count venue-scoped scheduled shifts and explicit attendance at an aware instant.

    Inputs must come from an authenticated, authorized, tenant-filtered store
    before this function is used in an HTTP handler. This is not an API.
    """
    if not isinstance(at, datetime) or at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("at must be timezone-aware")
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("venue_id required")
    instant = at.astimezone(timezone.utc)
    active = set()
    upcoming = 0
    for shift in shifts:
        if shift["venue_id"] != venue_id:
            continue
        start, end = shift["start"], shift["end"]
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, end)):
            raise ValueError("shift timestamps must be aware")
        if start >= end:
            raise ValueError("invalid shift interval")
        if start <= instant < end:
            active.add(shift["staff_id"])
        elif instant < start:
            upcoming += 1
    latest = {}
    for event in punches:
        if event["venue_id"] != venue_id:
            continue
        stamp = event["at"]
        if not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("punch timestamp must be aware")
        if event["kind"] not in ("in", "out"):
            raise ValueError("unknown punch kind")
        if stamp <= instant:
            staff = event["staff_id"]
            previous = latest.get(staff)
            if previous is None or (stamp, event["kind"]) > previous:
                latest[staff] = (stamp, event["kind"])
    return {
        "source": "provided_events",
        "as_of": instant.isoformat(),
        "scheduled_now": len(active),
        "clocked_in_now": sum(kind == "in" for _, kind in latest.values()),
        "upcoming_shift_count": upcoming,
        "note": "Presence uses explicit punch events, not scheduled shifts.",
    }
