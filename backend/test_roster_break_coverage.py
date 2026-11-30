import unittest
from datetime import datetime, timezone, timedelta
from roster_break_coverage import planned_break_coverage

T = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
S = dict(id='s1', venue_id='fictional-a', station_id='bar', start_utc=T, end_utc=T+timedelta(hours=2))
B = dict(venue_id='fictional-a', shift_id='s1', start_utc=T+timedelta(minutes=30), end_utc=T+timedelta(hours=1))

class BreakCoverageTests(unittest.TestCase):
    def project(self, shifts=None, breaks=None, venue='fictional-a'):
        return planned_break_coverage([S] if shifts is None else shifts, [B] if breaks is None else breaks,
                                      venue_id=venue, station_id='bar', start_utc=T, end_utc=T+timedelta(hours=2))
    def test_explicit_break_reduces_planned_coverage(self):
        self.assertEqual([x['scheduled_available'] for x in self.project()], [1, 0, 1])
        self.assertTrue(all(x['attendance'] == 'unknown' for x in self.project()))
    def test_missing_break_does_not_infer_actual_break(self):
        self.assertEqual([x['scheduled_available'] for x in self.project(breaks=[])], [1])
    def test_tenant_isolation(self):
        self.assertEqual([x['scheduled_available'] for x in self.project(venue='fictional-b')], [0])
    def test_reject_outside_shift(self):
        with self.assertRaises(ValueError):
            self.project(breaks=[{**B, 'end_utc': T+timedelta(hours=3)}])
    def test_reject_overlap(self):
        with self.assertRaises(ValueError):
            self.project(breaks=[B, {**B, 'start_utc': T+timedelta(minutes=45), 'end_utc': T+timedelta(minutes=75)}])
    def test_reject_naive_window(self):
        with self.assertRaises(ValueError):
            planned_break_coverage([], [], venue_id='fictional-a', station_id='bar',
                                   start_utc=T.replace(tzinfo=None), end_utc=T+timedelta(hours=2))

if __name__ == '__main__':
    unittest.main()
