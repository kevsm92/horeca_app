"""Offline, revision-specific roster acknowledgement events; no notifications or attendance inference."""
from datetime import datetime, timezone


def acknowledge_roster(*, principal, publication, acknowledged_at, previous_events=()):
    """Record an employee's explicit acknowledgement of their published roster revision.

    Callers must persist returned events append-only with transactional uniqueness on
    (venue_id, staff_id, week_start, revision). No roster editing or message delivery.
    """
    if not getattr(principal, 'authenticated', False):
        raise PermissionError('authentication required')
    venue = getattr(principal, 'venue_id', None)
    staff = getattr(principal, 'staff_id', None)
    if not isinstance(venue, str) or not venue or not isinstance(staff, str) or not staff:
        raise PermissionError('trusted staff and venue required')
    if getattr(principal, 'role', None) not in ('staff', 'manager', 'owner'):
        raise PermissionError('staff role required')
    if not isinstance(publication, dict) or publication.get('venue_id') != venue:
        raise PermissionError('cross-venue publication')
    if publication.get('status') != 'published' or type(publication.get('revision')) is not int or publication['revision'] < 1:
        raise ValueError('published revision required')
    week = publication.get('week_start')
    if not isinstance(week, str) or len(week) != 10:
        raise ValueError('week_start required')
    if not isinstance(acknowledged_at, datetime) or acknowledged_at.tzinfo is None or acknowledged_at.utcoffset() is None:
        raise ValueError('aware timestamp required')
    if not isinstance(previous_events, (list, tuple)):
        raise ValueError('events must be a sequence')
    key = (venue, staff, week, publication['revision'])
    for event in previous_events:
        if not isinstance(event, dict):
            raise ValueError('invalid event')
        if (event.get('venue_id'), event.get('staff_id'), event.get('week_start'), event.get('revision')) == key:
            raise ValueError('revision already acknowledged')
    return {'event_type': 'roster_revision_acknowledged', 'venue_id': venue,
            'staff_id': staff, 'week_start': week, 'revision': publication['revision'],
            'acknowledged_at_utc': acknowledged_at.astimezone(timezone.utc).isoformat(),
            'proves_attendance': False, 'notifications_sent': False}
