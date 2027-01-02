"""Offline reservation outcomes; no guest PII, live claims, or employee scoring."""
from datetime import datetime, timezone


def reservation_outcomes(*, principal, reservations, start_utc, end_utc):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    for stamp in (start_utc, end_utc):
        if not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError('aware bounds required')
    start, end = start_utc.astimezone(timezone.utc), end_utc.astimezone(timezone.utc)
    if start >= end or (end - start).days > 31:
        raise ValueError('invalid period')
    counts = None if reservations is None else dict(completed=0, cancelled=0, no_show=0)
    if counts is not None:
        seen = set()
        for row in reservations:
            if not isinstance(row, dict):
                raise ValueError('invalid record')
            if row.get('venue_id') != venue:
                continue
            rid, status, when = row.get('id'), row.get('status'), row.get('starts_at')
            if not isinstance(rid, str) or not rid.strip() or rid in seen:
                raise ValueError('duplicate or invalid id')
            seen.add(rid)
            if status not in ('confirmed', 'seated', 'completed', 'cancelled', 'no_show'):
                raise ValueError('invalid status')
            if not isinstance(when, datetime) or when.tzinfo is None or when.utcoffset() is None:
                raise ValueError('aware start required')
            if start <= when.astimezone(timezone.utc) < end and status in counts:
                counts[status] += 1
    return {'venue_id': venue, 'start_utc': start.isoformat(), 'end_utc': end.isoformat(),
            'is_live': False, 'source': 'offline_reservation_records' if counts is not None else 'not_connected',
            'outcomes': {key: {'status': 'unavailable' if counts is None else 'available',
                               'value': None if counts is None else counts[key]}
                         for key in ('completed', 'cancelled', 'no_show')}}
