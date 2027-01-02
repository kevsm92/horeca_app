"""Offline, synthetic weekly roster projection; not an HTTP authorization boundary."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

BRUSSELS = ZoneInfo('Europe/Brussels')


def weekly_snapshot(*, principal, venue_id, week_start, shifts):
    """Return scheduled shifts only; never infer actual attendance.

    Principal is assumed authenticated by a separate server boundary.
    This function independently rejects mismatched venue and non-manager roles.
    """
    if not isinstance(principal, dict) or principal.get('role') not in ('manager', 'owner') or principal.get('venue_id') != venue_id:
        raise PermissionError('manager access to this venue required')
    start = date.fromisoformat(week_start)
    if start.weekday() != 0:
        raise ValueError('week_start must be Monday')
    end = start + timedelta(days=7)
    rows = []
    for shift in shifts:
        if shift['venue_id'] != venue_id:
            continue
        begins = datetime.fromisoformat(shift['starts_at'])
        finishes = datetime.fromisoformat(shift['ends_at'])
        if begins.tzinfo is None or finishes.tzinfo is None or finishes <= begins:
            raise ValueError('shifts require ordered offset-aware timestamps')
        if not (start <= begins.astimezone(BRUSSELS).date() < end):
            continue
        rows.append({'id': shift['id'], 'staff_id': shift['staff_id'],
                     'station': shift['station'], 'starts_at': begins.isoformat(),
                     'ends_at': finishes.isoformat(), 'status': 'scheduled',
                     'attendance': 'unknown'})
    rows.sort(key=lambda row: (row['starts_at'], row['id']))
    return {'venue_id': venue_id, 'week_start': week_start, 'timezone': 'Europe/Brussels',
            'source': 'scheduled_shifts', 'attendance_source': 'unavailable',
            'shifts': rows}
