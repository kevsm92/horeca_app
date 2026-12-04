import unittest
from datetime import datetime, timezone
from operational_metric_contract import normalize_metric

NOW = datetime(2026, 12, 1, 19, 0, tzinfo=timezone.utc)
BASE = dict(venue_id='fictional-venue-a', metric='clocked_in_staff', state='available', value=0, observed_at='2026-12-01T18:59:00Z')

class MetricContractTests(unittest.TestCase):
    def test_valid_zero_is_distinct_from_unavailable(self):
        self.assertEqual(normalize_metric(BASE, expected_venue_id='fictional-venue-a', now=NOW)['value'], 0)
        unavailable = dict(BASE, state='unavailable', value=None)
        self.assertIsNone(normalize_metric(unavailable, expected_venue_id='fictional-venue-a', now=NOW)['value'])
    def test_cross_venue_denied(self):
        with self.assertRaises(PermissionError):
            normalize_metric(BASE, expected_venue_id='fictional-venue-b', now=NOW)
    def test_negative_and_boolean_rejected(self):
        for value in (-1, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_metric(dict(BASE, value=value), expected_venue_id='fictional-venue-a', now=NOW)
    def test_future_and_naive_timestamp_rejected(self):
        for stamp in ('2026-12-01T19:01:00Z', '2026-12-01T18:00:00'):
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                normalize_metric(dict(BASE, observed_at=stamp), expected_venue_id='fictional-venue-a', now=NOW)
    def test_unavailable_cannot_carry_value(self):
        with self.assertRaises(ValueError):
            normalize_metric(dict(BASE, state='unavailable'), expected_venue_id='fictional-venue-a', now=NOW)
    def test_unrecognized_metric_rejected(self):
        with self.assertRaises(ValueError):
            normalize_metric(dict(BASE, metric='employee_score'), expected_venue_id='fictional-venue-a', now=NOW)

if __name__ == '__main__':
    unittest.main()
