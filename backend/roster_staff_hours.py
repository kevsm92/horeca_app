"""Manager-only fictional weekly scheduled hours, never attendance or payroll."""
from datetime import datetime, timezone


def scheduled_hours_by_staff(*, principal, snapshot):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip() or not isinstance(snapshot, dict) or snapshot.get('venue_id') != venue:
        raise PermissionError('trusted venue mismatch')
    shifts = snapshot.get('shifts')
    if not isinstance(shifts, list):
        raise ValueError('shift list required')
    totals = {}
    seen = set()
    for shift in shifts:
        if not isinstance(shift, dict) or shift.get('venue_id') != venue:
            raise ValueError('invalid or cross-venue shift')
        sid, staff = shift.get('id'), shift.get('staff_id')
        if not isinstance(sid, str) or not sid or sid in seen or not isinstance(staff, str) or not staff:
            raise ValueError('missing/duplicate shift or staff')
        seen.add(sid)
        start, end = shift.get('start_utc'), shift.get('end_utc')
        if not isinstance(start, str) or not isinstance(end, str):
            raise ValueError('ISO timestamps required')
        try:
            a, b = datetime.fromisoformat(start), datetime.fromisoformat(end)
        except ValueError:
            raise ValueError('invalid timestamp') from None
        if any(t.tzinfo is None or t.utcoffset() is None for t in (a, b)) or b <= a:
            raise ValueError('aware positive shift interval required')
        seconds = int((b.astimezone(timezone.utc) - a.astimezone(timezone.utc)).total_seconds())
        if seconds > 24 * 3600:
            raise ValueError('shift exceeds review limit')
        totals[staff] = totals.get(staff, 0) + seconds
    return {'venue_id': venue, 'source': 'scheduled_roster_only', 'attendance_verified': False,
            'payroll_ready': False, 'staff': [{'staff_id': k, 'scheduled_minutes': v // 60}
                                              for k, v in sorted(totals.items())]}
