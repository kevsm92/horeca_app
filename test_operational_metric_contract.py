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
    def test_old_available_metric_is_downgraded_to_stale(self):
        old = dict(BASE, observed_at='2026-12-01T18:54:59Z')
        result = normalize_metric(old, expected_venue_id='fictional-venue-a', now=NOW, max_age_seconds=300)
        self.assertEqual(result['state'], 'stale')
        self.assertEqual(result['value'], 0)
    def test_freshness_boundary_is_inclusive_and_upstream_stale_is_preserved(self):
        boundary = dict(BASE, observed_at='2026-12-01T18:55:00Z')
        self.assertEqual(normalize_metric(boundary, expected_venue_id='fictional-venue-a', now=NOW, max_age_seconds=300)['state'], 'available')
        upstream = dict(BASE, state='stale')
        self.assertEqual(normalize_metric(upstream, expected_venue_id='fictional-venue-a', now=NOW)['state'], 'stale')
    def test_invalid_freshness_policy_rejected(self):
        for age in (-1, True, 1.5, '300'):
            with self.subTest(age=age), self.assertRaises(ValueError):
                normalize_metric(BASE, expected_venue_id='fictional-venue-a', now=NOW, max_age_seconds=age)
        with self.assertRaises(ValueError):
            normalize_metric(BASE, expected_venue_id='fictional-venue-a', now=NOW.replace(tzinfo=None))

if __name__ == '__main__':
    unittest.main()
