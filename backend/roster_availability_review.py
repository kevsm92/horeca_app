"""Offline manager-only availability conflicts for a fictional weekly roster.

Advisory only: never automatically penalize staff or publish a roster.
"""
from datetime import datetime, timezone


def review_availability(*, principal, snapshot, unavailable):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip() or not isinstance(snapshot, dict) or snapshot.get('venue_id') != venue:
        raise PermissionError('trusted venue mismatch')
    if not isinstance(unavailable, list) or not isinstance(snapshot.get('shifts'), list):
        raise ValueError('shift and unavailability lists required')

    def interval(record):
        if not isinstance(record, dict) or record.get('venue_id') != venue or not isinstance(record.get('staff_id'), str) or not record['staff_id']:
            raise ValueError('invalid or foreign record')
        try:
            start = datetime.fromisoformat(record['start_utc'])
            end = datetime.fromisoformat(record['end_utc'])
        except (ValueError, TypeError, KeyError):
            raise ValueError('invalid interval') from None
        if start.tzinfo is None or end.tzinfo is None or start.utcoffset() is None or end.utcoffset() is None or end <= start:
            raise ValueError('aware increasing interval required')
        return start.astimezone(timezone.utc), end.astimezone(timezone.utc)

    shifts = snapshot['shifts']
    ids = set()
    for shift in shifts:
        if not isinstance(shift, dict) or not isinstance(shift.get('id'), str) or not shift['id'] or shift['id'] in ids:
            raise ValueError('duplicate or invalid shift')
        ids.add(shift['id'])
        interval(shift)
    for block in unavailable:
        interval(block)
    conflicts = []
    for shift in shifts:
        start, end = interval(shift)
        for block in unavailable:
            bstart, bend = interval(block)
            if shift['staff_id'] == block['staff_id'] and start < bend and bstart < end:
                conflicts.append({'shift_id': shift['id'], 'staff_id': shift['staff_id'], 'reason': 'availability_overlap'})
                break
    return {'venue_id': venue, 'conflicts': sorted(conflicts, key=lambda x: x['shift_id']),
            'review_required': bool(conflicts), 'advisory_only': True, 'persisted': False}
