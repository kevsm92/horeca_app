"""Offline planned-break coverage projection; not attendance or legal compliance evidence."""
from datetime import datetime, timezone


def planned_break_coverage(shifts, breaks, *, venue_id, station_id, start_utc, end_utc):
    """Count scheduled station coverage excluding explicitly planned breaks.

    Missing breaks are unknown, not proof of no break. Caller must authorize
    manager access and derive venue_id from trusted identity.
    """
    def utc(dt):
        if not isinstance(dt, datetime) or dt.tzinfo is None or dt.utcoffset() is None:
            raise ValueError('timezone-aware datetime required')
        return dt.astimezone(timezone.utc)

    start, end = utc(start_utc), utc(end_utc)
    if start >= end:
        raise ValueError('invalid window')
    selected = {}
    for shift in shifts:
        if shift['venue_id'] != venue_id or shift['station_id'] != station_id:
            continue
        a, b = utc(shift['start_utc']), utc(shift['end_utc'])
        if a >= b or shift['id'] in selected:
            raise ValueError('invalid or duplicate shift')
        selected[shift['id']] = (a, b)
    intervals = []
    for br in breaks:
        if br['venue_id'] != venue_id:
            continue
        sid = br['shift_id']
        if sid not in selected:
            continue
        a, b = utc(br['start_utc']), utc(br['end_utc'])
        sa, sb = selected[sid]
        if not sa <= a < b <= sb:
            raise ValueError('break outside scheduled shift')
        intervals.append((sid, a, b))
    for sid in selected:
        ordered = sorted((a, b) for s, a, b in intervals if s == sid)
        if any(a < previous_end for (_, previous_end), (a, _) in zip(ordered, ordered[1:])):
            raise ValueError('overlapping planned breaks')
    boundaries = {start, end}
    for a, b in selected.values():
        boundaries.update((max(start, min(end, a)), max(start, min(end, b))))
    for _, a, b in intervals:
        boundaries.update((max(start, min(end, a)), max(start, min(end, b))))
    points = sorted(boundaries)
    output = []
    for a, b in zip(points, points[1:]):
        active = sum(sa <= a and b <= sb and not any(s == sid and ba < b and bb > a
                     for s, ba, bb in intervals) for sid, (sa, sb) in selected.items())
        output.append({'start_utc': a.isoformat(), 'end_utc': b.isoformat(),
                       'scheduled_available': active, 'attendance': 'unknown',
                       'breaks': 'planned_only'})
    return output
