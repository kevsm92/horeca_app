"""Synthetic manager reservation outcome trend contract tests."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from manager_reservation_outcome_series import reservation_outcome_series


class OutcomeSeriesTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role='manager', venue_id='fiction-a')
        self.start = datetime(2026, 11, 29, 8, tzinfo=timezone.utc)
        self.end = self.start + timedelta(hours=2)

    def call(self, rows, principal=None):
        return reservation_outcome_series(principal=principal or self.manager, reservations=rows,
                                          start=self.start, end=self.end)

    def test_status_tenant_and_half_open_bounds(self):
        def row(id, status, when, venue='fiction-a'):
            return dict(id=id, venue_id=venue, status=status, starts_at=when)
        rows = [row('a', 'completed', self.start), row('b', 'cancelled', self.start),
                row('c', 'no_show', self.start + timedelta(hours=1)),
                row('d', 'completed', self.end), row('e', 'cancelled', self.start, 'fiction-b'),
                row('f', 'confirmed', self.start)]
        hours = self.call(rows)['hours']
        self.assertEqual([(x['completed'], x['cancelled'], x['no_show']) for x in hours], [(1, 1, 0), (0, 0, 1)])
        self.assertFalse(self.call(rows)['is_live'])

    def test_unavailable_not_zero(self):
        self.assertIsNone(self.call(None)['hours'][0]['completed'])
        self.assertEqual(self.call([])['hours'][0]['completed'], 0)

    def test_access_control(self):
        for auth, role, venue in [(False, 'manager', 'fiction-a'), (True, 'staff', 'fiction-a'), (True, 'manager', '')]:
            with self.assertRaises(PermissionError):
                self.call([], SimpleNamespace(authenticated=auth, role=role, venue_id=venue))

    def test_invalid_records_and_bounds(self):
        row = dict(id='a', venue_id='fiction-a', status='completed', starts_at=self.start)
        for rows in ([row, row], [{**row, 'status': 'bogus'}], [{**row, 'starts_at': self.start.replace(tzinfo=None)}]):
            with self.assertRaises(ValueError):
                self.call(rows)
        with self.assertRaises(ValueError):
            reservation_outcome_series(principal=self.manager, reservations=[], start=self.start,
                                       end=self.end + timedelta(minutes=1))


if __name__ == '__main__':
    unittest.main()
