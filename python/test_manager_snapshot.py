"""Synthetic-only focused tests for manager workforce snapshot."""
import unittest
from datetime import datetime, timezone, timedelta
from manager_snapshot import workforce_snapshot

T = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)

def shift(venue, staff, start=T-timedelta(hours=1), end=T+timedelta(hours=1)):
    return dict(venue_id=venue, staff_id=staff, start=start, end=end)

def punch(venue, staff, kind, at):
    return dict(venue_id=venue, staff_id=staff, kind=kind, at=at)

class SnapshotTests(unittest.TestCase):
    def test_schedule_not_presence(self):
        result = workforce_snapshot("a", [shift("a", "s")], [], T)
        self.assertEqual((result["scheduled_now"], result["clocked_in_now"]), (1, 0))

    def test_clock_out_and_tenant_isolation(self):
        events = [punch("a", "s", "in", T-timedelta(minutes=40)),
                  punch("a", "s", "out", T-timedelta(minutes=10)),
                  punch("b", "x", "in", T-timedelta(minutes=5))]
        result = workforce_snapshot("a", [shift("a", "s"), shift("b", "x")], events, T)
        self.assertEqual((result["scheduled_now"], result["clocked_in_now"]), (1, 0))

    def test_unscheduled_presence_and_upcoming(self):
        result = workforce_snapshot("a", [shift("a", "s", T+timedelta(hours=1), T+timedelta(hours=2))],
                                    [punch("a", "x", "in", T)], T)
        self.assertEqual((result["scheduled_now"], result["clocked_in_now"], result["upcoming_shift_count"]), (0, 1, 1))

    def test_reject_naive_and_bad_intervals(self):
        with self.assertRaises(ValueError):
            workforce_snapshot("a", [], [], datetime(2026, 12, 2))
        with self.assertRaises(ValueError):
            workforce_snapshot("a", [shift("a", "s", T, T)], [], T)

    def test_future_punch_not_counted(self):
        result = workforce_snapshot("a", [], [punch("a", "s", "in", T+timedelta(minutes=1))], T)
        self.assertEqual(result["clocked_in_now"], 0)

if __name__ == "__main__":
    unittest.main()
