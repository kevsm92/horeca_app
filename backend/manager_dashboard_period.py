"""Manager dashboard reporting windows in a venue's IANA timezone.

Offline domain helper: caller must supply the trusted venue timezone, never a
client-provided timezone. End-exclusive UTC bounds prevent DST-hour errors.
"""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def reporting_window(*, principal, local_date, period, venue_timezone):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if type(local_date) is not date or local_date.isoformat() != str(local_date):
        raise ValueError('local_date must be a date')
    if period not in ('day', 'week', 'month'):
        raise ValueError('unsupported period')
    if not isinstance(venue_timezone, str) or not venue_timezone.strip():
        raise ValueError('trusted IANA timezone required')
    try:
        zone = ZoneInfo(venue_timezone)
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        raise ValueError('unknown IANA timezone') from None
    if period == 'day':
        start, end = local_date, local_date + timedelta(days=1)
    elif period == 'week':
        start = local_date - timedelta(days=local_date.weekday())
        end = start + timedelta(days=7)
    else:
        start = local_date.replace(day=1)
        end = start.replace(year=start.year + 1, month=1) if start.month == 12 else start.replace(month=start.month + 1)
    a = datetime.combine(start, time.min, zone).astimezone(timezone.utc)
    b = datetime.combine(end, time.min, zone).astimezone(timezone.utc)
    return {'venue_id': venue, 'period': period, 'timezone': venue_timezone,
            'local_start': start.isoformat(), 'local_end_exclusive': end.isoformat(),
            'start_utc': a.isoformat(), 'end_utc_exclusive': b.isoformat(),
            'source': 'calendar_bounds_only', 'metrics': 'not_loaded'}
