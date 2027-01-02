"""Offline KPI contract guard for manager dashboard. No network or DB access."""
from datetime import datetime, timezone

ALLOWED_STATES = frozenset({'available', 'unavailable', 'stale'})
ALLOWED_METRICS = frozenset({'accepted_orders', 'open_kitchen_tickets', 'occupied_tables', 'scheduled_shifts', 'clocked_in_staff', 'captured_revenue_cents'})


def normalize_metric(record, *, expected_venue_id, now, max_age_seconds=300):
    """Normalize a KPI and downgrade old observations to stale, never to zero.

    max_age_seconds is an explicit caller policy. The value is retained for
    audit/display, but consumers must not present stale values as current.
    """
    if not isinstance(record, dict) or type(expected_venue_id) is not str or not expected_venue_id:
        raise ValueError('invalid metric context')
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('now must be timezone aware')
    if type(max_age_seconds) is not int or max_age_seconds < 0:
        raise ValueError('max_age_seconds must be a nonnegative integer')
    if record.get('venue_id') != expected_venue_id:
        raise PermissionError('venue mismatch')
    if record.get('metric') not in ALLOWED_METRICS or record.get('state') not in ALLOWED_STATES:
        raise ValueError('unknown metric or state')
    state = record['state']
    value = record.get('value')
    if state == 'unavailable':
        if value is not None:
            raise ValueError('unavailable must have null value')
        return {'metric': record['metric'], 'state': state, 'value': None, 'observed_at': None}
    if type(value) is not int or value < 0:
        raise ValueError('available value must be a nonnegative integer')
    stamp = record.get('observed_at')
    if not isinstance(stamp, str):
        raise ValueError('missing timestamp')
    try:
        observed = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError('invalid timestamp') from exc
    if observed.tzinfo is None or observed.utcoffset() is None or observed.astimezone(timezone.utc) > now.astimezone(timezone.utc):
        raise ValueError('naive or future timestamp')
    age_seconds = (now.astimezone(timezone.utc) - observed.astimezone(timezone.utc)).total_seconds()
    normalized_state = 'stale' if state == 'stale' or age_seconds > max_age_seconds else 'available'
    return {'metric': record['metric'], 'state': normalized_state, 'value': value, 'observed_at': observed.astimezone(timezone.utc).isoformat()}
