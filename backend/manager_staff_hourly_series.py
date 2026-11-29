"""Offline manager-only scheduled staffing series; never infer attendance."""
from datetime import datetime, timedelta, timezone


def scheduled_staff_hourly_series(*, principal, shifts, start, end):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    for instant in (start, end):
        if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError('aware bounds required')
    first, last = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if any((first.minute, first.second, first.microsecond, last.minute, last.second, last.microsecond)):
        raise ValueError('UTC hour-aligned bounds required')
    hours = int((last - first).total_seconds() // 3600)
    if not 1 <= hours <= 168 or first + timedelta(hours=hours) != last:
        raise ValueError('range must be 1..168 whole hours')
    buckets = [{'hour_start_utc': (first + timedelta(hours=i)).isoformat(),
                'scheduled_staff': None if shifts is None else 0} for i in range(hours)]
    if shifts is not None:
        people = [set() for _ in range(hours)]
        seen = set()
        for shift in shifts:
            if not isinstance(shift, dict) or shift.get('venue_id') != venue:
                continue
            sid, staff = shift.get('id'), shift.get('staff_id')
            if not isinstance(sid, str) or not sid or sid in seen or not isinstance(staff, str) or not staff:
                raise ValueError('invalid or duplicate shift identity')
            seen.add(sid)
            begin, finish = shift.get('start_utc'), shift.get('end_utc')
            if any(not isinstance(x, datetime) or x.tzinfo is None or x.utcoffset() is None for x in (begin, finish)):
                raise ValueError('aware shift bounds required')
            begin, finish = begin.astimezone(timezone.utc), finish.astimezone(timezone.utc)
            if begin >= finish:
                raise ValueError('invalid shift interval')
            for i in range(hours):
                hour_start = first + timedelta(hours=i)
                if begin < hour_start + timedelta(hours=1) and finish > hour_start:
                    people[i].add(staff)
        for i, group in enumerate(people):
            buckets[i]['scheduled_staff'] = len(group)
    return {'venue_id': venue, 'source': 'trusted_shift_records' if shifts is not None else 'not_connected',
            'status': 'available' if shifts is not None else 'unavailable', 'is_live': False,
            'attendance_inferred_from_schedule': False, 'clocked_in_staff': None, 'hours': buckets}
