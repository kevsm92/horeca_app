import unittest
from datetime import datetime, timezone
from manager_metric_contract import metric_snapshot


class MetricContractTests(unittest.TestCase):
    def test_verified_zero_is_distinct_from_unavailable(self):
        now = datetime(2026, 12, 2, tzinfo=timezone.utc)
        self.assertEqual(metric_snapshot('orders', status='available', value=0, observed_at=now)['value'], 0)
        missing = metric_snapshot('sales', status='unavailable', reason='no verified source')
        self.assertIsNone(missing['value'])
        self.assertIsNone(missing['observed_at'])

    def test_rejects_unverified_live_figures(self):
        for status in ('unavailable', 'stale'):
            with self.assertRaises(ValueError):
                metric_snapshot('orders', status=status, value=0, reason='no source')
        with self.assertRaises(ValueError):
            metric_snapshot('orders', status='available', value=1, observed_at=datetime(2026, 12, 2))
        with self.assertRaises(ValueError):
            metric_snapshot('orders', status='available', value=True, observed_at=datetime.now(timezone.utc))
        with self.assertRaises(ValueError):
            metric_snapshot('orders', status='available', value=-1, observed_at=datetime.now(timezone.utc))

    def test_stale_requires_reason_and_keeps_only_timestamp(self):
        now = datetime(2026, 12, 2, tzinfo=timezone.utc)
        snapshot = metric_snapshot('tickets', status='stale', reason='source lag', observed_at=now)
        self.assertEqual(snapshot['observed_at'], '2026-12-02T00:00:00Z')
        self.assertIsNone(snapshot['value'])
        with self.assertRaises(ValueError):
            metric_snapshot('tickets', status='stale')


if __name__ == '__main__':
    unittest.main()
