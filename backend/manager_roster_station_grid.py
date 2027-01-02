"""Offline manager station/day roster grid, using schedules only (not attendance)."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def station_week_grid(*, principal, shifts, monday, tz_name='Europe/Brussels'):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if type(monday) is not date or monday.weekday() != 0:
        raise ValueError('Monday date required')
    tz = ZoneInfo(tz_name)
    boundaries = [datetime.combine(monday + timedelta(days=i), datetime.min.time(), tzinfo=tz).astimezone(timezone.utc) for i in range(8)]
    grid = {}
    seen = set()
    for shift in shifts:
        if shift['venue_id'] != venue:
            continue
        sid, station, staff = shift['id'], shift['station'], shift['staff_id']
        if not all(isinstance(v, str) and v.strip() for v in (sid, station, staff)) or sid in seen:
            raise ValueError('invalid or duplicate shift identifier')
        seen.add(sid)
        start, end = shift['start_utc'], shift['end_utc']
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, end)):
            raise ValueError('aware shift times required')
        start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        if start >= end:
            raise ValueError('invalid shift interval')
        for i in range(7):
            if start < boundaries[i+1] and end > boundaries[i]:
                grid.setdefault(station, [set() for _ in range(7)])[i].add(staff)
    return {'venue_id': venue, 'week_start': monday.isoformat(), 'timezone': tz_name,
            'source': 'scheduled_shifts_only', 'actual_presence': 'unknown',
            'dates': [(monday + timedelta(days=i)).isoformat() for i in range(7)],
            'stations': [{'station': name, 'scheduled_unique_staff_by_day': [len(day) for day in grid[name]]}
                         for name in sorted(grid)]}
