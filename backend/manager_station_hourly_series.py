"""Offline manager station/hour coverage from fictional schedules, never presence."""
from datetime import datetime, timedelta, timezone


def station_hourly_series(*, principal, shifts, start, end):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    for instant in (start, end):
        if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError('aware bounds required')
    first, last = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if any((first.minute, first.second, first.microsecond, last.minute, last.second, last.microsecond)):
        raise ValueError('UTC hour alignment required')
    hours = int((last - first).total_seconds() // 3600)
    if not 1 <= hours <= 168 or first + timedelta(hours=hours) != last:
        raise ValueError('range must be 1..168 whole hours')
    if shifts is None:
        return {'venue_id': venue, 'status': 'unavailable', 'source': 'not_connected',
                'is_live': False, 'actual_presence': 'unknown', 'hours': None}
    buckets = [{} for _ in range(hours)]
    seen = set()
    for shift in shifts:
        if not isinstance(shift, dict):
            raise ValueError('invalid shift')
        if shift.get('venue_id') != venue:
            continue
        sid, staff, station = (shift.get(key) for key in ('id', 'staff_id', 'station'))
        if any(not isinstance(value, str) or not value.strip() for value in (sid, staff, station)) or sid in seen:
            raise ValueError('invalid or duplicate shift identity')
        seen.add(sid)
        a, b = shift.get('start_utc'), shift.get('end_utc')
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (a, b)):
            raise ValueError('aware shift times required')
        a, b = a.astimezone(timezone.utc), b.astimezone(timezone.utc)
        if a >= b:
            raise ValueError('invalid shift interval')
        for i in range(hours):
            hour = first + timedelta(hours=i)
            if a < hour + timedelta(hours=1) and b > hour:
                buckets[i].setdefault(station, set()).add(staff)
    return {'venue_id': venue, 'status': 'available', 'source': 'trusted_scheduled_shifts',
            'is_live': False, 'actual_presence': 'unknown',
            'hours': [{'hour_start_utc': (first + timedelta(hours=i)).isoformat(),
                       'scheduled_unique_staff_by_station': {k: len(v) for k, v in sorted(bucket.items())}}
                      for i, bucket in enumerate(buckets)]}
