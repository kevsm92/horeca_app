"""Offline manager preview of station coverage lost/gained by a roster revision.

Scheduled coverage only, not actual attendance. No writes or notifications.
"""
from roster_coverage import station_coverage


def preview_coverage_impact(*, principal, before, after, window_start, window_end, stations):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise ValueError('roster snapshots required')
    if before.get('venue_id') != venue or after.get('venue_id') != venue:
        raise PermissionError('foreign roster snapshot')
    if before.get('week_start') != after.get('week_start') or not isinstance(before.get('week_start'), str):
        raise ValueError('roster week mismatch')
    for snapshot in (before, after):
        shifts = snapshot.get('shifts')
        if not isinstance(shifts, list):
            raise ValueError('shift list required')
        ids = set()
        for shift in shifts:
            if not isinstance(shift, dict) or shift.get('venue_id') != venue:
                raise PermissionError('foreign or invalid shift')
            sid = shift.get('id')
            if not isinstance(sid, str) or not sid or sid in ids:
                raise ValueError('missing or duplicate shift id')
            ids.add(sid)
    args = dict(principal=principal, window_start=window_start, window_end=window_end, stations=stations)
    old = station_coverage(shifts=before['shifts'], **args)
    new = station_coverage(shifts=after['shifts'], **args)
    changes = []
    for previous, proposed in zip(old['stations'], new['stations']):
        if previous['uncovered'] != proposed['uncovered']:
            changes.append({'station': previous['station'], 'before_uncovered': previous['uncovered'],
                            'after_uncovered': proposed['uncovered'], 'status': 'manager_review_required'})
    return {'venue_id': venue, 'week_start': before['week_start'],
            'source': 'scheduled_shifts_only', 'presence': 'unknown',
            'persisted': False, 'changes': changes}
