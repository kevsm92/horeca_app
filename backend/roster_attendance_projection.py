"""Offline attendance evidence projection for manager roster; never infer from schedule."""
from datetime import datetime


def attendance_by_shift(*, venue_id, shift_ids, punch_events, as_of):
    """Return bool or None (unknown), keyed by shift ID; caller enforces RBAC."""
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("venue required")
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("aware as_of required")
    ids = set(shift_ids)
    if len(ids) != len(shift_ids) or any(not isinstance(i, str) or not i for i in ids):
        raise ValueError("unique shift ids required")
    latest = {}
    for event in punch_events:
        if event["venue_id"] != venue_id or event["shift_id"] not in ids:
            continue
        at = event["at"]
        if not isinstance(at, datetime) or at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("aware punch time required")
        if event["kind"] not in ("clock_in", "clock_out"):
            raise ValueError("invalid punch kind")
        if at > as_of:
            continue
        sid = event["shift_id"]
        if sid not in latest or at > latest[sid]["at"]:
            latest[sid] = event
        elif at == latest[sid]["at"] and event["kind"] != latest[sid]["kind"]:
            raise ValueError("conflicting simultaneous punch events")
    return {sid: (latest[sid]["kind"] == "clock_in" if sid in latest else None) for sid in ids}
