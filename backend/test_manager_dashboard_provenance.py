import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from manager_dashboard_snapshot import compose_dashboard
from manager_dashboard_provenance import metric_provenance


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.now = datetime(2026, 11, 30, 16, tzinfo=timezone.utc)
        self.snap = {'venue_id': 'fictional-a', 'as_of_utc': self.now.isoformat(), 'is_live': False,
                     'scheduled_staff': {'status': 'available', 'value': 2}}
        self.dashboard = compose_dashboard(principal=self.p, as_of=self.now, snapshots={'staff': self.snap})
        self.sources = {'staff': {'venue_id': 'fictional-a', 'mode': 'synthetic',
                                  'observed_at_utc': '2026-11-30T15:50:00+00:00'}}

    def test_available_has_timestamp_and_synthetic_label(self):
        r = metric_provenance(principal=self.p, dashboard=self.dashboard, sources=self.sources)
        self.assertEqual(r['metrics']['scheduled_staff']['data_mode'], 'synthetic')
        self.assertFalse(r['metrics']['scheduled_staff']['is_live'])
        self.assertIsNone(r['metrics']['captured_revenue']['observed_at_utc'])

    def test_missing_provenance_fails_closed(self):
        with self.assertRaises(ValueError):
            metric_provenance(principal=self.p, dashboard=self.dashboard, sources={})

    def test_tenant_role_and_future_timestamp(self):
        for p in (SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'),
                  SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-b')):
            with self.assertRaises((ValueError, PermissionError)):
                metric_provenance(principal=p, dashboard=self.dashboard, sources=self.sources)
        self.sources['staff']['observed_at_utc'] = '2026-12-01T00:00:00+00:00'
        with self.assertRaises(ValueError):
            metric_provenance(principal=self.p, dashboard=self.dashboard, sources=self.sources)

    def test_reject_false_unavailable_zero(self):
        self.dashboard['metrics']['captured_revenue'] = {'status': 'unavailable', 'value_cents': 0}
        with self.assertRaises(ValueError):
            metric_provenance(principal=self.p, dashboard=self.dashboard, sources=self.sources)


if __name__ == '__main__':
    unittest.main(verbosity=2)
