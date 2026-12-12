"""Offline manager KPI snapshot. API callers must separately enforce authentication/RBAC."""
from datetime import timezone


def build_snapshot(venue_id, source_rows, observed_at):
    """Aggregate trusted venue-scoped rows; None means unavailable, not zero."""
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError('venue_id required')
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ValueError('timezone-aware observed_at required')
    if not isinstance(source_rows, dict):
        raise ValueError('source_rows must be a mapping')
    allowed = ('accepted_orders', 'open_tickets', 'occupied_tables')
    if set(source_rows) - set(allowed):
        raise ValueError('unknown source')
    metrics = {}
    for key in allowed:
        rows = source_rows.get(key)
        if rows is None:
            metrics[key] = {'status': 'unavailable', 'value': None}
            continue
        if not isinstance(rows, (list, tuple)):
            raise ValueError('source rows must be a sequence')
        if any(not isinstance(row, dict) or 'venue_id' not in row or 'id' not in row for row in rows):
            raise ValueError('malformed source row')
        ids = [row['id'] for row in rows if row['venue_id'] == venue_id]
        if len(ids) != len(set(ids)):
            raise ValueError('duplicate source id')
        metrics[key] = {'status': 'available', 'value': len(ids)}
    return {'venue_id': venue_id, 'as_of': observed_at.astimezone(timezone.utc).isoformat(),
            'data_kind': 'offline_snapshot', 'metrics': metrics}
