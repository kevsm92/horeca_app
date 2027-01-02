"""Offline manager-only hourly reservation outcomes; never a live attendance claim."""
from datetime import datetime, timedelta, timezone


def reservation_outcome_series(*, principal, reservations, start, end):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    for stamp in (start, end):
        if not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError('aware bounds required')
    first, last = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if any((first.minute, first.second, first.microsecond, last.minute, last.second, last.microsecond)):
        raise ValueError('UTC hour alignment required')
    hours = int((last - first).total_seconds() // 3600)
    if not 1 <= hours <= 168 or first + timedelta(hours=hours) != last:
        raise ValueError('range must be 1..168 whole hours')
    keys = ('completed', 'cancelled', 'no_show')
    buckets = [dict(hour_start_utc=(first + timedelta(hours=i)).isoformat(),
                    **{key: None if reservations is None else 0 for key in keys}) for i in range(hours)]
    if reservations is not None:
        seen = set()
        for row in reservations:
            if not isinstance(row, dict):
                raise ValueError('invalid reservation')
            if row.get('venue_id') != venue:
                continue
            rid, status, stamp = row.get('id'), row.get('status'), row.get('starts_at')
            if not isinstance(rid, str) or not rid.strip() or rid in seen:
                raise ValueError('duplicate or invalid reservation id')
            seen.add(rid)
            if status not in ('confirmed', 'seated', *keys):
                raise ValueError('invalid status')
            if not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
                raise ValueError('aware reservation start required')
            when = stamp.astimezone(timezone.utc)
            if status in keys and first <= when < last:
                buckets[int((when - first).total_seconds() // 3600)][status] += 1
    return {'venue_id': venue, 'is_live': False,
            'source': 'offline_reservation_records' if reservations is not None else 'not_connected',
            'status': 'available' if reservations is not None else 'unavailable', 'hours': buckets}
