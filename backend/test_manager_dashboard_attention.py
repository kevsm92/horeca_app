import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from manager_dashboard_attention import dashboard_attention, REQUIRED

class AttentionTests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.d = {'venue_id': 'fictional-a', 'source': 'offline_trusted_snapshots', 'is_live': False,
                  'as_of_utc': datetime(2026, 11, 29, 9, tzinfo=timezone.utc).isoformat(),
                  'metrics': {k: {'status': 'unavailable', 'value': None} for keys in REQUIRED.values() for k in keys}}

    def test_missing_sources_are_actionable_not_zero(self):
        result = dashboard_attention(principal=self.p, dashboard=self.d)
        self.assertEqual(result['unavailable_domain_count'], 5)
        self.assertFalse(result['is_live'])
        self.assertEqual(result['attention'][0]['missing_metrics'], ['scheduled_staff', 'clocked_in_staff'])

    def test_available_source_disappears_from_queue(self):
        for key in REQUIRED['staff']:
            self.d['metrics'][key] = {'status': 'available', 'value': 0}
        result = dashboard_attention(principal=self.p, dashboard=self.d)
        self.assertEqual(result['unavailable_domain_count'], 4)
        self.assertNotIn('staff', [x['domain'] for x in result['attention']])

    def test_manager_tenant_and_trust_gates(self):
        for role, venue in [('staff', 'fictional-a'), ('manager', 'fictional-b')]:
            with self.assertRaises((PermissionError, ValueError)):
                dashboard_attention(principal=SimpleNamespace(authenticated=True, role=role, venue_id=venue), dashboard=self.d)
        self.d['is_live'] = True
        with self.assertRaises(ValueError):
            dashboard_attention(principal=self.p, dashboard=self.d)

    def test_reject_invalid_timestamp_and_false_unavailable(self):
        self.d['as_of_utc'] = '2026-11-29T09:00:00'
        with self.assertRaises(ValueError):
            dashboard_attention(principal=self.p, dashboard=self.d)
        self.d['as_of_utc'] = '2026-11-29T09:00:00+00:00'
        self.d['metrics']['accepted_orders'] = {'status': 'unavailable', 'value': 0}
        with self.assertRaises(ValueError):
            dashboard_attention(principal=self.p, dashboard=self.d)

if __name__ == '__main__':
    unittest.main(verbosity=2)
