"""Offline manager review of roster shifts crossing timezone offset changes.

Flags offset transitions; never changes shifts or attendance.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def review_timezone_transitions(*, principal, venue_timezone, shifts):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    try:
        zone = ZoneInfo(venue_timezone)
    except (ZoneInfoNotFoundError, TypeError, ValueError, KeyError):
        raise ValueError('invalid venue timezone') from None
    if not isinstance(shifts, list):
        raise ValueError('shifts must be a list')
    review = []
    seen = set()
    for shift in shifts:
        if not isinstance(shift, dict) or shift.get('venue_id') != venue:
            raise ValueError('cross-venue or invalid shift')
        sid = shift.get('id')
        if not isinstance(sid, str) or not sid or sid in seen:
            raise ValueError('invalid or duplicate shift id')
        seen.add(sid)
        try:
            start = datetime.fromisoformat(shift['start_at'])
            end = datetime.fromisoformat(shift['end_at'])
        except (KeyError, TypeError, ValueError):
            raise ValueError('invalid shift timestamp') from None
        if any(t.tzinfo is None or t.utcoffset() is None for t in (start, end)):
            raise ValueError('offset-aware shift timestamps required')
        if end.astimezone(timezone.utc) <= start.astimezone(timezone.utc):
            raise ValueError('shift end must follow start')
        if start.astimezone(zone).utcoffset() != start.utcoffset() or end.astimezone(zone).utcoffset() != end.utcoffset():
            raise ValueError('shift offset inconsistent with venue timezone')
        seconds = (end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds()
        if seconds > 36 * 3600:
            raise ValueError('shift exceeds 36-hour review scope')
        if start.utcoffset() != end.utcoffset():
            review.append({'shift_id': sid, 'reason': 'timezone_offset_transition',
                           'elapsed_minutes': int(seconds // 60),
                           'action': 'manager_review_local_wall_time'})
    return {'venue_id': venue, 'venue_timezone': venue_timezone,
            'review_required': review, 'is_attendance': False, 'source': 'offline_roster'}
