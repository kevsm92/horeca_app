import unittest
from datetime import datetime, timezone
from operational_kpi import manager_order_snapshot

NOW = datetime(2026, 12, 2, 8, tzinfo=timezone.utc)

class SnapshotTests(unittest.TestCase):
    def call(self, orders, role='manager', venue='v1', as_of=NOW):
        return manager_order_snapshot(actor_role=role, actor_venue=venue, orders=orders, as_of=as_of)

    def test_isolation_and_status(self):
        data = [{'venue_id':'v1','status':'accepted','total_cents':1250},
                {'venue_id':'v2','status':'accepted','total_cents':90000},
                {'venue_id':'v1','status':'draft','total_cents':700}]
        result = self.call(data)
        self.assertEqual((result['accepted_orders'],result['accepted_order_value_cents']), (1,1250))
        self.assertIsNone(result['captured_revenue_cents'])

    def test_unavailable_not_zero(self):
        self.assertIsNone(self.call(None)['accepted_orders'])
        self.assertEqual(self.call([])['accepted_orders'],0)

    def test_manager_only(self):
        with self.assertRaises(PermissionError): self.call([],role='staff')
        with self.assertRaises(PermissionError): self.call([],venue='')

    def test_reject_invalid_money_and_naive_time(self):
        for cents in [-1, True, 2.5, None]:
            with self.subTest(cents=cents), self.assertRaises(ValueError):
                self.call([{'venue_id':'v1','status':'accepted','total_cents':cents}])
        with self.assertRaises(ValueError): self.call([],as_of=datetime(2026,12,2))

if __name__ == '__main__': unittest.main()
