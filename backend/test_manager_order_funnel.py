import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from manager_order_funnel import order_funnel

NOW = datetime(2026, 11, 30, 7, tzinfo=timezone.utc)
P = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')

def event(order, state, revision, venue='fictional-a'):
    return dict(order_id=order, state=state, revision=revision, venue_id=venue, occurred_at=NOW)

class FunnelTests(unittest.TestCase):
    def test_latest_revision_not_double_counted(self):
        r = order_funnel(principal=P, as_of=NOW, events=[event('one', 'accepted', 1), event('one', 'served', 2), event('two', 'cancelled', 1)])
        self.assertEqual(r['total_orders'], 2)
        self.assertEqual(r['by_state']['served'], 1)
        self.assertEqual(r['by_state']['accepted'], 0)
        self.assertIsNone(r['captured_revenue_cents'])
        self.assertFalse(r['is_live'])
    def test_empty_is_explicit_snapshot_not_live(self):
        self.assertEqual(order_funnel(principal=P, as_of=NOW, events=[])['total_orders'], 0)
    def test_cross_venue_rejected(self):
        with self.assertRaises(ValueError):
            order_funnel(principal=P, as_of=NOW, events=[event('one', 'accepted', 1, 'fictional-b')])
    def test_staff_forbidden(self):
        with self.assertRaises(PermissionError):
            order_funnel(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), as_of=NOW, events=[])
    def test_duplicate_and_future_rejected(self):
        with self.assertRaises(ValueError):
            order_funnel(principal=P, as_of=NOW, events=[event('one', 'accepted', 1), event('one', 'served', 1)])
        future = event('one', 'accepted', 1)
        future['occurred_at'] = NOW + timedelta(seconds=1)
        with self.assertRaises(ValueError):
            order_funnel(principal=P, as_of=NOW, events=[future])

if __name__ == '__main__':
    unittest.main()
