"""Synthetic/offline manager table utilization; not a live occupancy claim."""
from datetime import datetime, timezone


def table_utilization(*, principal, tables, as_of):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError('aware as_of required')
    now = as_of.astimezone(timezone.utc)
    if tables is None:
        return {'venue_id': venue, 'as_of_utc': now.isoformat(), 'status': 'unavailable', 'occupied': None, 'total': None, 'basis_points': None, 'reason': 'not_connected', 'is_live': False}
    ids = set()
    occupied = total = 0
    for table in tables:
        if not isinstance(table, dict):
            raise ValueError('invalid table')
        if table.get('venue_id') != venue:
            continue
        tid = table.get('id')
        if not isinstance(tid, str) or not tid.strip() or tid in ids:
            raise ValueError('duplicate/invalid table ID')
        ids.add(tid)
        seats, guests = table.get('capacity'), table.get('seated_guests')
        if type(seats) is not int or not 1 <= seats <= 100 or type(guests) is not int or not 0 <= guests <= seats:
            raise ValueError('invalid physical capacity/guests')
        if type(table.get('occupied')) is not bool or table['occupied'] != (guests > 0):
            raise ValueError('occupancy mismatch')
        observed = table.get('observed_at')
        if not isinstance(observed, datetime) or observed.tzinfo is None or observed.utcoffset() is None or observed.astimezone(timezone.utc) > now:
            raise ValueError('invalid observation')
        total += 1
        occupied += int(table['occupied'])
    return {'venue_id': venue, 'as_of_utc': now.isoformat(), 'status': 'available' if total else 'unavailable',
            'occupied': occupied if total else None, 'total': total if total else None,
            'basis_points': (occupied * 10000 // total) if total else None,
            'reason': None if total else 'no_physical_tables', 'is_live': False}
