"""Offline manager data-source recovery queue; never fabricates KPI values."""
DOMAINS = ('staff', 'orders', 'kitchen', 'tables', 'reservations')
REMEDIATION = {
    'staff': 'Verify roster and kiosk punch event ingestion',
    'orders': 'Verify accepted-order event ingestion',
    'kitchen': 'Verify kitchen ticket projection',
    'tables': 'Verify seating-session projection',
    'reservations': 'Verify reservation projection',
}

def dashboard_recovery_queue(*, principal, health):
    """List unavailable/partial sources for human investigation, not staff scoring."""
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager access required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(health, dict) or health.get('venue_id') != venue or health.get('is_live') is not False:
        raise ValueError('untrusted source health')
    sources = health.get('sources')
    if not isinstance(sources, list) or len(sources) != len(DOMAINS):
        raise ValueError('incomplete source health')
    seen, tasks = set(), []
    for source in sources:
        if not isinstance(source, dict):
            raise ValueError('invalid source')
        domain, status = source.get('domain'), source.get('status')
        if domain not in DOMAINS or domain in seen or status not in ('available', 'partial', 'unavailable'):
            raise ValueError('invalid source state')
        seen.add(domain)
        missing = source.get('unavailable_metrics')
        if not isinstance(missing, list) or any(not isinstance(m, str) or not m for m in missing) or len(set(missing)) != len(missing):
            raise ValueError('invalid unavailable metric names')
        if (status == 'available') != (len(missing) == 0):
            raise ValueError('inconsistent source state')
        if status != 'available':
            tasks.append({'domain': domain, 'state': status, 'missing_metrics': list(missing),
                          'suggested_check': REMEDIATION[domain], 'requires_human_review': True})
    return {'venue_id': venue, 'is_live': False, 'recovery_items': tasks,
            'note': 'Diagnostic suggestions only; not evidence of live service or employee performance'}
