"""Offline manager order-state funnel from trusted synthetic event snapshots.

Caller must load events from an authenticated, venue-scoped server repository.
No HTTP route or live/payment claim is made by this module.
"""
from datetime import datetime, timezone

STATES = frozenset({'accepted', 'preparing', 'ready', 'served', 'cancelled'})


def order_funnel(*, principal, as_of, events):
    if getattr(principal, 'authenticated', False) is not True or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError('aware snapshot time required')
    if not isinstance(events, (tuple, list)):
        raise ValueError('trusted event sequence required')
    latest = {}
    for event in events:
        if not isinstance(event, dict) or event.get('venue_id') != venue:
            raise ValueError('cross-venue or invalid event')
        order_id, state, stamp = event.get('order_id'), event.get('state'), event.get('occurred_at')
        if not isinstance(order_id, str) or not order_id.strip() or state not in STATES or not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError('invalid order event')
        if stamp > as_of:
            raise ValueError('future order event')
        revision = event.get('revision')
        if type(revision) is not int or revision < 1:
            raise ValueError('positive integer revision required')
        previous = latest.get(order_id)
        if previous is not None and revision <= previous[0]:
            raise ValueError('duplicate or out-of-order revision')
        latest[order_id] = (revision, state)
    counts = {state: 0 for state in sorted(STATES)}
    for _, state in latest.values():
        counts[state] += 1
    return {'venue_id': venue, 'as_of_utc': as_of.astimezone(timezone.utc).isoformat(),
            'source': 'offline_trusted_order_events', 'is_live': False,
            'status': 'available', 'total_orders': len(latest), 'by_state': counts,
            'captured_revenue_cents': None}
