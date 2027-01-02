"""Focused synthetic manager staffing-series tests."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from manager_staff_hourly_series import scheduled_staff_hourly_series


class StaffSeriesTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.start = datetime(2026, 11, 29, 8, tzinfo=timezone.utc)
        self.end = self.start + timedelta(hours=2)

    def run_series(self, shifts):
        return scheduled_staff_hourly_series(principal=self.manager, shifts=shifts, start=self.start, end=self.end)

    def test_overlap_unique_staff_and_venue(self):
        row = dict(id='s1', venue_id='fictional-a', staff_id='fictional-worker', start_utc=self.start, end_utc=self.start + timedelta(minutes=30))
        rows = [row, {**row, 'id': 's2', 'start_utc': self.start + timedelta(minutes=20), 'end_utc': self.start + timedelta(minutes=90)},
                {**row, 'id': 'other', 'venue_id': 'fictional-b', 'staff_id': 'other'}]
        result = self.run_series(rows)
        self.assertEqual([h['scheduled_staff'] for h in result['hours']], [1, 1])
        self.assertIsNone(result['clocked_in_staff'])
        self.assertFalse(result['attendance_inferred_from_schedule'])

    def test_unknown_distinct_from_empty(self):
        self.assertIsNone(self.run_series(None)['hours'][0]['scheduled_staff'])
        self.assertEqual(self.run_series([])['hours'][0]['scheduled_staff'], 0)

    def test_manager_gate(self):
        for role, authenticated in [('staff', True), ('manager', False)]:
            with self.assertRaises(PermissionError):
                scheduled_staff_hourly_series(principal=SimpleNamespace(role=role, authenticated=authenticated, venue_id='fictional-a'), shifts=[], start=self.start, end=self.end)

    def test_reject_invalid_and_duplicates(self):
        row = dict(id='s1', venue_id='fictional-a', staff_id='worker', start_utc=self.start, end_utc=self.end)
        for rows in ([row, row], [{**row, 'end_utc': self.start}], [{**row, 'start_utc': self.start.replace(tzinfo=None)}]):
            with self.assertRaises(ValueError):
                self.run_series(rows)

    def test_bounds(self):
        with self.assertRaises(ValueError):
            scheduled_staff_hourly_series(principal=self.manager, shifts=[], start=self.start, end=self.end + timedelta(days=8))


if __name__ == '__main__':
    unittest.main()
