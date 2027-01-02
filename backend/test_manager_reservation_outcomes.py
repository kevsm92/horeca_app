import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from manager_reservation_outcomes import reservation_outcomes

class Tests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.start = datetime(2026, 11, 29, tzinfo=timezone.utc)
        self.end = self.start + timedelta(days=1)

    def call(self, records):
        return reservation_outcomes(principal=self.p, reservations=records, start_utc=self.start, end_utc=self.end)

    def test_missing_distinct_from_empty(self):
        self.assertIsNone(self.call(None)['outcomes']['completed']['value'])
        self.assertEqual(self.call([])['outcomes']['completed']['value'], 0)

    def test_period_and_tenant(self):
        rows = [dict(id='a', venue_id='fictional-a', status='completed', starts_at=self.start),
                dict(id='b', venue_id='fictional-a', status='cancelled', starts_at=self.end),
                dict(id='c', venue_id='fictional-b', status='no_show', starts_at=self.start)]
        self.assertEqual(self.call(rows)['outcomes']['completed']['value'], 1)
        self.assertEqual(self.call(rows)['outcomes']['cancelled']['value'], 0)

    def test_invalid_and_duplicates(self):
        row = dict(id='a', venue_id='fictional-a', status='completed', starts_at=self.start)
        with self.assertRaises(ValueError): self.call([row, row])
        with self.assertRaises(ValueError): self.call([{**row, 'status':'unknown'}])
        with self.assertRaises(ValueError): self.call([{**row, 'starts_at':self.start.replace(tzinfo=None)}])

    def test_manager_gate(self):
        self.p.role = 'staff'
        with self.assertRaises(PermissionError): self.call([])

    def test_invalid_period(self):
        with self.assertRaises(ValueError):
            reservation_outcomes(principal=self.p, reservations=[], start_utc=self.end, end_utc=self.start)

if __name__ == '__main__': unittest.main()
