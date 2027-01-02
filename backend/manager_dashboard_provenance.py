"""Offline manager KPI provenance projection; never upgrades mock data to live."""
from datetime import datetime, timezone
from manager_dashboard_snapshot import METRICS


def metric_provenance(*, principal, dashboard, sources):
    """Expose per-domain provenance without exposing raw operational records.

    sources is a trusted server-side map, not a client request body.
    """
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(dashboard, dict) or dashboard.get('venue_id') != venue or dashboard.get('source') != 'offline_trusted_snapshots' or dashboard.get('is_live') is not False:
        raise ValueError('untrusted dashboard')
    expected = {key for group in METRICS.values() for key in group}
    metrics = dashboard.get('metrics')
    if not isinstance(metrics, dict) or set(metrics) != expected or not isinstance(sources, dict) or set(sources) - set(METRICS):
        raise ValueError('invalid metric or source set')
    try:
        as_of = datetime.fromisoformat(dashboard['as_of_utc'])
    except (ValueError, TypeError, KeyError):
        raise ValueError('invalid dashboard timestamp') from None
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError('aware dashboard timestamp required')
    result = {}
    for domain, keys in METRICS.items():
        record = sources.get(domain)
        if record is not None:
            if not isinstance(record, dict) or record.get('venue_id') != venue or record.get('mode') not in ('synthetic', 'offline'):
                raise ValueError('untrusted provenance')
            try:
                observed = datetime.fromisoformat(record['observed_at_utc'])
            except (ValueError, TypeError, KeyError):
                raise ValueError('invalid source timestamp') from None
            if observed.tzinfo is None or observed.utcoffset() is None or observed > as_of or observed.astimezone(timezone.utc).utcoffset() is None:
                raise ValueError('invalid source observation instant')
            stamp = observed.astimezone(timezone.utc).isoformat()
        else:
            stamp = None
        for key in keys:
            metric = metrics[key]
            if not isinstance(metric, dict) or metric.get('status') not in ('available', 'unavailable'):
                raise ValueError('invalid metric status')
            if metric['status'] == 'unavailable' and (metric.get('value') is not None or metric.get('value_cents') is not None):
                raise ValueError('unavailable metric cannot have value')
            if metric['status'] == 'available' and record is None:
                raise ValueError('available metric lacks provenance')
            result[key] = {'status': metric['status'], 'source_domain': domain,
                           'observed_at_utc': stamp if metric['status'] == 'available' else None,
                           'data_mode': record['mode'] if record and metric['status'] == 'available' else 'unavailable',
                           'is_live': False}
    return {'venue_id': venue, 'as_of_utc': as_of.astimezone(timezone.utc).isoformat(),
            'is_live': False, 'metrics': result}
