import unittest
from types import SimpleNamespace
from manager_dashboard_action_queue import dashboard_recovery_queue, DOMAINS

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, role='manager', venue_id='synthetic-a')
        self.health = {'venue_id': 'synthetic-a', 'is_live': False, 'sources': [
            {'domain': domain, 'status': 'available', 'unavailable_metrics': []} for domain in DOMAINS]}

    def test_available_sources_have_no_recovery_items(self):
        self.assertEqual(dashboard_recovery_queue(principal=self.principal, health=self.health)['recovery_items'], [])

    def test_partial_source_has_manual_diagnostic(self):
        self.health['sources'][1] = {'domain': 'orders', 'status': 'partial', 'unavailable_metrics': ['captured_revenue']}
        item = dashboard_recovery_queue(principal=self.principal, health=self.health)['recovery_items'][0]
        self.assertTrue(item['requires_human_review'])
        self.assertEqual(item['missing_metrics'], ['captured_revenue'])
        self.assertNotIn('value', item)

    def test_cross_venue_and_role_denied(self):
        self.health['venue_id'] = 'synthetic-b'
        with self.assertRaises(ValueError):
            dashboard_recovery_queue(principal=self.principal, health=self.health)
        self.health['venue_id'] = 'synthetic-a'
        with self.assertRaises(PermissionError):
            dashboard_recovery_queue(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='synthetic-a'), health=self.health)

    def test_duplicate_and_inconsistent_states_rejected(self):
        self.health['sources'][1]['domain'] = 'staff'
        with self.assertRaises(ValueError):
            dashboard_recovery_queue(principal=self.principal, health=self.health)
        self.health['sources'][1]['domain'] = 'orders'
        self.health['sources'][1]['status'] = 'unavailable'
        with self.assertRaises(ValueError):
            dashboard_recovery_queue(principal=self.principal, health=self.health)

if __name__ == '__main__':
    unittest.main(verbosity=2)
