"""Advisory long-shift review for fictional weekly roster data; never a legal finding."""
from datetime import datetime, timezone


def long_shift_review(*, principal, shifts, threshold_minutes=600):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if type(threshold_minutes) is not int or not 1 <= threshold_minutes <= 1440:
        raise ValueError('threshold_minutes must be 1..1440')
    alerts, seen = [], set()
    for shift in shifts:
        if shift['venue_id'] != venue:
            continue
        sid = shift['id']
        if not isinstance(sid, str) or not sid.strip() or sid in seen:
            raise ValueError('unique shift ID required')
        seen.add(sid)
        start, end = shift['start_utc'], shift['end_utc']
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, end)):
            raise ValueError('timezone-aware shift times required')
        minutes = (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds() / 60
        if minutes <= 0 or minutes != int(minutes):
            raise ValueError('positive whole-minute shift duration required')
        if minutes > threshold_minutes:
            alerts.append({'shift_id': sid, 'duration_minutes': int(minutes), 'threshold_minutes': threshold_minutes,
                           'reason': 'scheduled_duration_exceeds_venue_review_threshold'})
    return {'venue_id': venue, 'source': 'scheduled_shifts_only', 'attendance': 'unknown',
            'legal_compliance': 'not_assessed', 'requires_human_review': True,
            'alerts': sorted(alerts, key=lambda a: a['shift_id'])}
