"""Mask stale/offline KPI domains; never transform stale data into live figures."""
from datetime import datetime, timezone
from copy import deepcopy

from manager_dashboard_snapshot import METRICS


def mask_stale_metrics(*, principal, dashboard, watermarks):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager access required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(dashboard, dict) or not isinstance(watermarks, dict):
        raise ValueError('invalid inputs')
    for obj in (dashboard, watermarks):
        if obj.get('venue_id') != venue or obj.get('is_live') is not False:
            raise ValueError('untrusted venue or live assertion')
        stamp = obj.get('as_of_utc')
        if not isinstance(stamp, str):
            raise ValueError('timestamp required')
        try:
            dt = datetime.fromisoformat(stamp)
        except ValueError:
            raise ValueError('invalid timestamp') from None
        if dt.tzinfo is None or dt.utcoffset() is None:
            raise ValueError('aware timestamp required')
    if datetime.fromisoformat(dashboard['as_of_utc']).astimezone(timezone.utc) != datetime.fromisoformat(watermarks['as_of_utc']).astimezone(timezone.utc):
        raise ValueError('snapshot time mismatch')
    if dashboard.get('source') != 'offline_trusted_snapshots' or watermarks.get('source') != 'offline_observation_metadata':
        raise ValueError('untrusted provenance')
    metrics, marks = dashboard.get('metrics'), watermarks.get('watermarks')
    if not isinstance(metrics, dict) or set(metrics) != {k for keys in METRICS.values() for k in keys}:
        raise ValueError('invalid metrics contract')
    if not isinstance(marks, dict) or set(marks) != set(METRICS):
        raise ValueError('incomplete watermarks')
    output = deepcopy(metrics)
    for domain, keys in METRICS.items():
        mark = marks[domain]
        if not isinstance(mark, dict) or mark.get('status') not in ('fresh', 'stale', 'unavailable'):
            raise ValueError('invalid watermark status')
        for key in keys:
            metric = output[key]
            if not isinstance(metric, dict) or metric.get('status') not in ('available', 'unavailable'):
                raise ValueError('invalid metric status')
            if metric['status'] == 'unavailable' and any(metric.get(f) is not None for f in ('value', 'value_cents')):
                raise ValueError('unavailable metric has value')
            if mark['status'] != 'fresh':
                output[key] = {'status': 'unavailable', 'value': None, 'reason': 'source_' + mark['status']}
    return {'venue_id': venue, 'as_of_utc': dashboard['as_of_utc'], 'is_live': False,
            'source': 'offline_freshness_mask', 'metrics': output}


if __name__ == '__main__':
    import unittest
    from types import SimpleNamespace
    from manager_dashboard_snapshot import compose_dashboard
    from manager_kpi_source_watermark import source_watermarks

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
            self.now = datetime(2026, 11, 30, 3, tzinfo=timezone.utc)
            self.d = compose_dashboard(principal=self.p, as_of=self.now, snapshots={
                'orders': {'venue_id': 'fictional-a', 'as_of_utc': self.now.isoformat(), 'is_live': False,
                           'accepted_orders': {'status': 'available', 'value': 5}}})
            self.w = source_watermarks(principal=self.p, as_of=self.now, observations={
                'orders': {'venue_id': 'fictional-a', 'observed_at': self.now}})

        def test_fresh_retained_missing_masked(self):
            r = mask_stale_metrics(principal=self.p, dashboard=self.d, watermarks=self.w)
            self.assertEqual(r['metrics']['accepted_orders']['value'], 5)
            self.assertEqual(r['metrics']['occupied_tables']['reason'], 'source_unavailable')
            self.assertFalse(r['is_live'])

        def test_stale_masks_without_mutation(self):
            self.w['watermarks']['orders']['status'] = 'stale'
            r = mask_stale_metrics(principal=self.p, dashboard=self.d, watermarks=self.w)
            self.assertIsNone(r['metrics']['accepted_orders']['value'])
            self.assertEqual(self.d['metrics']['accepted_orders']['value'], 5)

        def test_tenant_and_role(self):
            with self.assertRaises(PermissionError):
                mask_stale_metrics(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), dashboard=self.d, watermarks=self.w)
            self.w['venue_id'] = 'fictional-b'
            with self.assertRaises(ValueError):
                mask_stale_metrics(principal=self.p, dashboard=self.d, watermarks=self.w)

        def test_timestamp_and_provenance(self):
            self.w['as_of_utc'] = '2026-11-29T03:00:00+00:00'
            with self.assertRaises(ValueError):
                mask_stale_metrics(principal=self.p, dashboard=self.d, watermarks=self.w)
            self.w['as_of_utc'] = self.now.isoformat()
            self.w['source'] = 'client'
            with self.assertRaises(ValueError):
                mask_stale_metrics(principal=self.p, dashboard=self.d, watermarks=self.w)

    unittest.main(verbosity=2)
