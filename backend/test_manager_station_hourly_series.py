import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from manager_station_hourly_series import station_hourly_series


class StationSeriesTests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.start = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
        self.end = self.start + timedelta(hours=2)

    def run_series(self, shifts):
        return station_hourly_series(principal=self.p, shifts=shifts, start=self.start, end=self.end)

    def test_overlap_deduplicates_staff_per_station_and_hour(self):
        def shift(sid, staff, station, a, b, venue='fictional-a'):
            return dict(id=sid, staff_id=staff, station=station, start_utc=a, end_utc=b, venue_id=venue)
        rows = [shift('1', 'A', 'bar', self.start, self.end),
                shift('2', 'A', 'bar', self.start, self.end),
                shift('3', 'B', 'kitchen', self.start + timedelta(minutes=30), self.end),
                shift('4', 'C', 'bar', self.start, self.end, 'fictional-b')]
        result = self.run_series(rows)
        self.assertEqual(result['hours'][0]['scheduled_unique_staff_by_station'], {'bar': 1, 'kitchen': 1})
        self.assertEqual(result['hours'][1]['scheduled_unique_staff_by_station'], {'bar': 1, 'kitchen': 1})
        self.assertEqual(result['actual_presence'], 'unknown')
        self.assertFalse(result['is_live'])

    def test_missing_source_not_zero(self):
        self.assertIsNone(self.run_series(None)['hours'])
        self.assertEqual(self.run_series(None)['status'], 'unavailable')

    def test_auth_and_tenant(self):
        self.p.role = 'staff'
        with self.assertRaises(PermissionError):
            self.run_series([])
        self.p.role = 'manager'
        self.assertEqual(self.run_series([dict(venue_id='fictional-b')])['hours'][0]['scheduled_unique_staff_by_station'], {})

    def test_invalid_times_and_duplicate_id(self):
        with self.assertRaises(ValueError):
            station_hourly_series(principal=self.p, shifts=[], start=self.start, end=self.start + timedelta(minutes=30))
        row = dict(id='x', staff_id='A', station='bar', venue_id='fictional-a', start_utc=self.start, end_utc=self.end)
        with self.assertRaises(ValueError):
            self.run_series([row, row])


if __name__ == '__main__':
    unittest.main()
