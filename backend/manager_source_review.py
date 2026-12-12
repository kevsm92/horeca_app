"""Manager-only offline acknowledgement of a dashboard source outage.

Acknowledging a diagnostic never changes its availability or KPI value.
Persistence and authenticated HTTP wiring are intentionally out of scope.
"""
from datetime import datetime, timezone


def acknowledge_source_issue(*, principal, recovery_queue, domain, note, at_utc):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager access required')
    venue = getattr(principal, 'venue_id', None)
    actor = getattr(principal, 'staff_id', None)
    if not isinstance(venue, str) or not venue.strip() or not isinstance(actor, str) or not actor.strip():
        raise PermissionError('trusted venue and actor required')
    if not isinstance(recovery_queue, dict) or recovery_queue.get('venue_id') != venue or recovery_queue.get('is_live') is not False:
        raise ValueError('trusted offline recovery queue required')
    items = recovery_queue.get('recovery_items')
    if not isinstance(items, list) or not isinstance(domain, str):
        raise ValueError('invalid recovery queue or domain')
    matches = [item for item in items if isinstance(item, dict) and item.get('domain') == domain]
    if len(matches) != 1 or matches[0].get('state') not in ('partial', 'unavailable') or matches[0].get('requires_human_review') is not True:
        raise ValueError('exactly one unresolved source issue required')
    if not isinstance(note, str) or not note.strip() or len(note.strip()) > 500:
        raise ValueError('nonempty review note of at most 500 characters required')
    if not isinstance(at_utc, datetime) or at_utc.tzinfo is None or at_utc.utcoffset() is None:
        raise ValueError('aware timestamp required')
    stamp = at_utc.astimezone(timezone.utc).isoformat()
    return {'event_type': 'dashboard_source_issue_acknowledged', 'venue_id': venue,
            'actor_staff_id': actor, 'domain': domain, 'source_state': matches[0]['state'],
            'reviewed_at_utc': stamp, 'note': note.strip(), 'changes_source_state': False,
            'automatic_recovery': False}
