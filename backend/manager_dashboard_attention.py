"""Manager-only offline attention queue for missing operational sources."""
from datetime import datetime

REQUIRED = {
    'staff': ('scheduled_staff', 'clocked_in_staff'),
    'orders': ('accepted_orders', 'accepted_order_value', 'captured_revenue'),
    'kitchen': ('open_tickets',),
    'tables': ('occupied_tables',),
    'reservations': ('upcoming_reservations', 'seated_reservations'),
}


def dashboard_attention(*, principal, dashboard):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(dashboard, dict) or dashboard.get('venue_id') != venue or dashboard.get('source') != 'offline_trusted_snapshots' or dashboard.get('is_live') is not False:
        raise ValueError('untrusted dashboard')
    stamp = dashboard.get('as_of_utc')
    try:
        instant = datetime.fromisoformat(stamp)
    except (ValueError, TypeError):
        raise ValueError('invalid timestamp') from None
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError('timestamp must be timezone-aware')
    metrics = dashboard.get('metrics')
    if not isinstance(metrics, dict) or set(metrics) != {k for group in REQUIRED.values() for k in group}:
        raise ValueError('invalid metric set')
    attention = []
    for domain, keys in REQUIRED.items():
        missing = []
        for key in keys:
            metric = metrics[key]
            if not isinstance(metric, dict) or metric.get('status') not in ('available', 'unavailable'):
                raise ValueError('invalid metric state')
            if metric['status'] == 'unavailable':
                if metric.get('value') is not None or metric.get('value_cents') is not None:
                    raise ValueError('unavailable is not zero')
                missing.append(key)
        if missing:
            attention.append({'domain': domain, 'status': 'source_unavailable', 'missing_metrics': missing,
                              'action': 'verify_trusted_source_connection'})
    return {'venue_id': venue, 'as_of_utc': stamp, 'is_live': False,
            'attention': attention, 'unavailable_domain_count': len(attention)}
