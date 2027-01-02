"""Manager-only offline roster staff-day coverage (scheduled, never attendance)."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


def scheduled_staff_days(*, principal, roster, timezone_name='Europe/Brussels'):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(roster, dict) or roster.get('venue_id') != venue or roster.get('source') != 'persisted_roster':
        raise ValueError('untrusted or cross-venue roster')
    try:
        monday = date.fromisoformat(roster['week_start'])
        tz = ZoneInfo(timezone_name)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError('invalid week or timezone') from exc
    if monday.weekday() != 0 or monday.isoformat() != roster['week_start']:
        raise ValueError('canonical Monday required')
    if roster.get('status') == 'missing':
        return {'venue_id': venue, 'week_start': monday.isoformat(), 'status': 'unavailable', 'days': None, 'attendance': 'not_inferred'}
    if roster.get('status') not in ('draft', 'published') or not isinstance(roster.get('shifts'), list):
        raise ValueError('invalid roster state')
    begin = datetime.combine(monday, datetime.min.time(), tzinfo=tz)
    end = datetime.combine(monday + timedelta(days=7), datetime.min.time(), tzinfo=tz)
    day_staff = [set() for _ in range(7)]
    for shift in roster['shifts']:
        if not isinstance(shift, dict) or shift.get('venue_id') != venue or not isinstance(shift.get('staff_id'), str) or not shift['staff_id'].strip():
            raise ValueError('invalid shift identity')
        try:
            start = datetime.fromisoformat(shift['start'])
            finish = datetime.fromisoformat(shift['end'])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError('invalid shift time') from exc
        if start.tzinfo is None or finish.tzinfo is None or start.utcoffset() is None or finish.utcoffset() is None or finish <= start:
            raise ValueError('invalid shift interval')
        cursor = max(start.astimezone(tz), begin)
        stop = min(finish.astimezone(tz), end)
        while cursor < stop:
            index = (cursor.date() - monday).days
            if 0 <= index < 7:
                day_staff[index].add(shift['staff_id'])
            next_day = datetime.combine(cursor.date() + timedelta(days=1), datetime.min.time(), tzinfo=tz)
            cursor = min(next_day, stop)
    return {'venue_id': venue, 'week_start': monday.isoformat(), 'status': roster['status'],
            'days': [{'date': (monday + timedelta(days=i)).isoformat(), 'scheduled_staff': len(ids)} for i, ids in enumerate(day_staff)],
            'attendance': 'not_inferred'}
