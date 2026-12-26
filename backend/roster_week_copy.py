"""Prepare an offline draft for the next week from a published fictional roster.

Caller must derive principal from authenticated session and persist with CAS.
No presence, payroll or notification records are copied.
"""
from datetime import date, datetime, timedelta, timezone


def prepare_next_week_draft(*, principal, source, target_week_start):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue or not isinstance(source, dict) or source.get('venue_id') != venue:
        raise PermissionError('venue mismatch')
    if source.get('status') != 'published':
        raise ValueError('only published weeks can be copied')
    try:
        source_monday = date.fromisoformat(source['week_start'])
        target_monday = date.fromisoformat(target_week_start)
    except (KeyError, TypeError, ValueError):
        raise ValueError('invalid week') from None
    if source_monday.weekday() or target_monday.weekday() or target_monday != source_monday + timedelta(days=7):
        raise ValueError('target must be the following Monday')
    shifts = source.get('shifts')
    if not isinstance(shifts, list):
        raise ValueError('invalid shifts')
    copied = []
    seen = set()
    for shift in shifts:
        if not isinstance(shift, dict) or shift.get('venue_id') != venue or not isinstance(shift.get('id'), str) or not shift['id'] or shift['id'] in seen:
            raise ValueError('invalid shift identity or venue')
        seen.add(shift['id'])
        try:
            start = datetime.fromisoformat(shift['start_utc'])
            end = datetime.fromisoformat(shift['end_utc'])
        except (KeyError, TypeError, ValueError):
            raise ValueError('invalid shift interval') from None
        if start.tzinfo is None or end.tzinfo is None or start.utcoffset() is None or end.utcoffset() is None or end <= start:
            raise ValueError('invalid shift interval')
        if not (source_monday <= start.date() < source_monday + timedelta(days=7)):
            raise ValueError('shift outside source week')
        copied.append({'id': f"{target_week_start}:{shift['id']}", 'venue_id': venue,
                       'staff_id': shift['staff_id'], 'station': shift['station'],
                       'start_utc': (start + timedelta(days=7)).astimezone(timezone.utc).isoformat(),
                       'end_utc': (end + timedelta(days=7)).astimezone(timezone.utc).isoformat()})
    return {'venue_id': venue, 'week_start': target_week_start, 'status': 'draft', 'shifts': copied}
