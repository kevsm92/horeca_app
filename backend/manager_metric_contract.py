"""Pure Python contract for manager KPI availability; no I/O or live sources."""
from datetime import datetime, timezone

_ALLOWED = {'available', 'unavailable', 'stale'}


def metric_snapshot(name, *, status, value=None, observed_at=None, reason=None):
    """Return a JSON-safe KPI, never treating missing evidence as a zero count."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError('metric name required')
    if status not in _ALLOWED:
        raise ValueError('invalid metric status')
    if status == 'available':
        if type(value) is not int or value < 0:
            raise ValueError('available metric requires nonnegative integer')
        if not isinstance(observed_at, datetime) or observed_at.tzinfo is None or observed_at.utcoffset() is None:
            raise ValueError('available metric requires timezone-aware timestamp')
        if reason is not None:
            raise ValueError('available metric cannot carry unavailability reason')
    else:
        if value is not None:
            raise ValueError('unavailable/stale metrics cannot expose a numeric value')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('unavailable/stale metric requires reason')
        if observed_at is not None and (not isinstance(observed_at, datetime) or observed_at.tzinfo is None or observed_at.utcoffset() is None):
            raise ValueError('timestamp must be timezone aware')
    return {'metric': name.strip(), 'status': status, 'value': value,
            'observed_at': observed_at.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z') if observed_at else None,
            'reason': reason}
