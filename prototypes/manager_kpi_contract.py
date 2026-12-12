"""Offline synthetic manager KPI contract for issue #4; no live source or network."""
from datetime import datetime, timezone
from typing import Optional

METRICS = ('clocked_in_staff', 'scheduled_shifts', 'accepted_orders',
           'open_kitchen_tickets', 'occupied_tables', 'captured_sales_cents')


def snapshot(venue_id: str, observed_at: datetime, values: dict[str, Optional[int]],
             *, source: str = 'synthetic') -> dict:
    if source != 'synthetic':
        raise ValueError('only synthetic source permitted in this offline prototype')
    if not venue_id or not venue_id.strip():
        raise ValueError('venue required')
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ValueError('timezone-aware observation required')
    if set(values) != set(METRICS):
        raise ValueError('all metric keys required; unavailable must be explicit')
    metrics = {}
    for key in METRICS:
        value = values[key]
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f'invalid {key}')
        metrics[key] = {'status': 'unavailable' if value is None else 'available',
                        'value': value}
    return {'schema_version': 1, 'venue_id': venue_id,
            'observed_at': observed_at.isoformat(), 'source': source,
            'metrics': metrics, 'live': False}


if __name__ == '__main__':
    import unittest

    class SnapshotTests(unittest.TestCase):
        def setUp(self):
            self.values = dict.fromkeys(METRICS)
            self.when = datetime(2026, 12, 2, 0, 0, tzinfo=timezone.utc)

        def test_unavailable_not_zero(self):
            result = snapshot('fictional-venue-a', self.when, self.values)
            self.assertIsNone(result['metrics']['captured_sales_cents']['value'])
            self.assertEqual(result['metrics']['captured_sales_cents']['status'], 'unavailable')
            self.assertFalse(result['live'])

        def test_zero_is_valid_and_distinct(self):
            self.values['clocked_in_staff'] = 0
            result = snapshot('fictional-venue-a', self.when, self.values)
            self.assertEqual(result['metrics']['clocked_in_staff'], {'status': 'available', 'value': 0})

        def test_reject_invalid_values(self):
            for bad in (-1, 1.5, True, '2'):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    snapshot('fictional-venue-a', self.when, {**self.values, 'accepted_orders': bad})

        def test_reject_missing_metric(self):
            with self.assertRaises(ValueError):
                snapshot('fictional-venue-a', self.when, {})

        def test_reject_naive_time(self):
            with self.assertRaises(ValueError):
                snapshot('fictional-venue-a', datetime(2026, 12, 2), self.values)

        def test_reject_non_synthetic(self):
            with self.assertRaises(ValueError):
                snapshot('fictional-venue-a', self.when, self.values, source='live')

    unittest.main()
