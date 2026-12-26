"""Offline, synthetic-safe weekly roster projection; not an authenticated API.

Callers MUST derive venue_id from authenticated server session, never request input.
Scheduled shifts are not evidence of actual attendance.
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BRUSSELS = ZoneInfo('Europe/Brussels')


def weekly_roster(shifts, *, venue_id, week_start):
    """Return Mon-Sun planned shifts, rejecting invalid/foreign venue records.

    Each shift has id, venue_id, staff_id, station_id, starts_at, ends_at;
    timestamps must be timezone-aware datetimes. No personal names or punch data.
    """
    if not isinstance(week_start, date) or isinstance(week_start, datetime) or week_start.weekday() != 0:
        raise ValueError('week_start must be a Monday date')
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError('venue_id required')
    beginning = datetime.combine(week_start, datetime.min.time(), BRUSSELS)
    ending = datetime.combine(week_start + timedelta(days=7), datetime.min.time(), BRUSSELS)
    result = []
    seen = set()
    for shift in shifts:
        if shift['venue_id'] != venue_id:
            continue
        start, end = shift['starts_at'], shift['ends_at']
        if not isinstance(start, datetime) or not isinstance(end, datetime) or start.tzinfo is None or end.tzinfo is None or start.utcoffset() is None or end.utcoffset() is None:
            raise ValueError('shift timestamps must be timezone-aware')
        if end.astimezone(timezone.utc) <= start.astimezone(timezone.utc):
            raise ValueError('shift end must follow start')
        if not all(isinstance(shift[k], str) and shift[k].strip() for k in ('id', 'staff_id', 'station_id')):
            raise ValueError('shift identifiers required')
        if shift['id'] in seen:
            raise ValueError('duplicate shift ID')
        seen.add(shift['id'])
        if start < ending and end > beginning:
            result.append({'id': shift['id'], 'staff_id': shift['staff_id'],
                           'station_id': shift['station_id'],
                           'starts_at': start.isoformat(), 'ends_at': end.isoformat(),
                           'status': 'scheduled'})
    result.sort(key=lambda item: (item['starts_at'], item['id']))
    return {'venue_id': venue_id, 'week_start': week_start.isoformat(),
            'timezone': 'Europe/Brussels', 'attendance': 'unavailable',
            'shifts': result}
