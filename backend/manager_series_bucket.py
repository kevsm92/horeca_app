"""Bounded, offline time-series bucket projection for manager charts.

No interpolation: absent observations remain unavailable, never zero.
"""
from datetime import datetime, timezone


def bucket_series(*, principal, venue_id, points, bucket_minutes=60):
    """Return one most-recent observation per UTC bucket, preserving gaps.

    Input points are trusted, venue-scoped snapshots with aware timestamps and
    nonnegative integer values or explicit unavailable status. No I/O.
    """
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager access required')
    if not isinstance(venue_id, str) or not venue_id or venue_id != getattr(principal, 'venue_id', None):
        raise PermissionError('venue mismatch')
    if type(bucket_minutes) is not int or bucket_minutes not in (15, 30, 60):
        raise ValueError('unsupported bucket')
    if not isinstance(points, (list, tuple)) or len(points) > 1000:
        raise ValueError('invalid series length')
    buckets = {}
    for p in points:
        if not isinstance(p, dict) or p.get('venue_id') != venue_id:
            raise ValueError('untrusted point venue')
        dt = p.get('observed_at')
        if not isinstance(dt, datetime) or dt.tzinfo is None or dt.utcoffset() is None:
            raise ValueError('aware timestamp required')
        status = p.get('status')
        value = p.get('value')
        if status not in ('available', 'unavailable') or (status == 'available' and (type(value) is not int or value < 0)) or (status == 'unavailable' and value is not None):
            raise ValueError('invalid observation')
        utc = dt.astimezone(timezone.utc)
        minute = (utc.hour * 60 + utc.minute) // bucket_minutes * bucket_minutes
        start = utc.replace(hour=minute // 60, minute=minute % 60, second=0, microsecond=0)
        key = start.isoformat().replace('+00:00', 'Z')
        candidate = (utc, status, value)
        if key not in buckets or utc > buckets[key][0]:
            buckets[key] = candidate
        elif utc == buckets[key][0] and (status, value) != buckets[key][1:]:
            raise ValueError('conflicting same-instant observations')
    return [{'bucket_start_utc': key, 'status': buckets[key][1], 'value': buckets[key][2]}
            for key in sorted(buckets)]
