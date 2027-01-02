"""Offline manager dashboard period comparison; missing data is never zero."""
from datetime import datetime


def compare_kpi_periods(*, principal, current, previous, metric):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    snapshots = []
    for snapshot in (current, previous):
        if not isinstance(snapshot, dict) or snapshot.get('venue_id') != venue or snapshot.get('is_live') is not False or snapshot.get('source') != 'offline_trusted_snapshots':
            raise ValueError('untrusted or cross-venue snapshot')
        try:
            stamp = datetime.fromisoformat(snapshot['as_of_utc'])
        except (KeyError, TypeError, ValueError):
            raise ValueError('invalid timestamp') from None
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError('aware timestamp required')
        snapshots.append(stamp)
    if snapshots[0] <= snapshots[1]:
        raise ValueError('current snapshot must follow previous')
    from manager_dashboard_snapshot import METRICS
    allowed = {key for keys in METRICS.values() for key in keys}
    if metric not in allowed:
        raise ValueError('unknown metric')
    values = []
    for snapshot in (current, previous):
        entry = snapshot.get('metrics', {}).get(metric)
        if not isinstance(entry, dict) or entry.get('status') not in ('available', 'unavailable'):
            raise ValueError('invalid metric state')
        value = entry.get('value_cents') if metric in ('accepted_order_value', 'captured_revenue') else entry.get('value')
        if entry['status'] == 'unavailable':
            if value is not None:
                raise ValueError('unavailable metric contains value')
            values.append(None)
        elif type(value) is not int or value < 0:
            raise ValueError('nonnegative integer metric required')
        else:
            values.append(value)
    return {'venue_id': venue, 'metric': metric, 'current_as_of_utc': snapshots[0].isoformat(),
            'previous_as_of_utc': snapshots[1].isoformat(), 'is_live': False,
            'status': 'unavailable' if None in values else 'available',
            'delta': None if None in values else values[0] - values[1],
            'unit': 'EUR_cents' if metric in ('accepted_order_value', 'captured_revenue') else 'count'}


if __name__ == '__main__':
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
            self.base = {'venue_id': 'fictional-a', 'is_live': False, 'source': 'offline_trusted_snapshots'}
            self.current = dict(self.base, as_of_utc='2026-11-28T22:00:00+00:00', metrics={'accepted_orders': {'status': 'available', 'value': 4}})
            self.previous = dict(self.base, as_of_utc='2026-11-28T21:00:00+00:00', metrics={'accepted_orders': {'status': 'available', 'value': 7}})

        def test_signed_delta(self):
            self.assertEqual(compare_kpi_periods(principal=self.p, current=self.current, previous=self.previous, metric='accepted_orders')['delta'], -3)

        def test_missing_not_zero(self):
            self.previous['metrics']['accepted_orders'] = {'status': 'unavailable', 'value': None}
            result = compare_kpi_periods(principal=self.p, current=self.current, previous=self.previous, metric='accepted_orders')
            self.assertEqual((result['status'], result['delta']), ('unavailable', None))

        def test_tenant_role_and_live_rejected(self):
            with self.assertRaises(PermissionError):
                compare_kpi_periods(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), current=self.current, previous=self.previous, metric='accepted_orders')
            for change in ({'venue_id': 'fictional-b'}, {'is_live': True}):
                with self.assertRaises(ValueError):
                    compare_kpi_periods(principal=self.p, current=dict(self.current, **change), previous=self.previous, metric='accepted_orders')

        def test_invalid_money_and_order(self):
            with self.assertRaises(ValueError):
                compare_kpi_periods(principal=self.p, current=self.previous, previous=self.current, metric='accepted_orders')
            self.current['metrics']['accepted_orders']['value'] = True
            with self.assertRaises(ValueError):
                compare_kpi_periods(principal=self.p, current=self.current, previous=self.previous, metric='accepted_orders')

    unittest.main(verbosity=2)
