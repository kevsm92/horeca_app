import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from manager_series_bucket import bucket_series


class BucketTests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')

    def point(self, minute, status='available', value=0, venue='fictional-a'):
        return {'venue_id': venue, 'observed_at': datetime(2026, 12, 2, 8, minute, tzinfo=timezone.utc), 'status': status, 'value': value}

    def test_latest_and_explicit_missing(self):
        result = bucket_series(principal=self.p, venue_id='fictional-a', points=[self.point(40, 'unavailable', None), self.point(5, value=4)])
        self.assertEqual(result, [{'bucket_start_utc': '2026-12-02T08:00:00Z', 'status': 'unavailable', 'value': None}])

    def test_zero_and_timezone(self):
        p = self.point(0)
        p['observed_at'] = p['observed_at'].astimezone(timezone(timedelta(hours=1)))
        self.assertEqual(bucket_series(principal=self.p, venue_id='fictional-a', points=[p])[0]['value'], 0)

    def test_tenant_role_and_invalid_data(self):
        with self.assertRaises(PermissionError):
            bucket_series(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), venue_id='fictional-a', points=[])
        with self.assertRaises(ValueError):
            bucket_series(principal=self.p, venue_id='fictional-a', points=[self.point(0, venue='fictional-b')])
        with self.assertRaises(ValueError):
            bucket_series(principal=self.p, venue_id='fictional-a', points=[self.point(0, value=True)])
        with self.assertRaises(ValueError):
            bucket_series(principal=self.p, venue_id='fictional-a', points=[self.point(0), self.point(0, value=1)])


if __name__ == '__main__':
    unittest.main()
