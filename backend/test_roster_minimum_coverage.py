import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from roster_minimum_coverage import minimum_station_coverage

class MinimumCoverageTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="a")
        self.shifts = [
            {"id": "s1", "venue_id": "a", "station": "bar", "start_utc": self.start, "end_utc": self.start + timedelta(hours=2)},
            {"id": "s2", "venue_id": "a", "station": "bar", "start_utc": self.start + timedelta(hours=1), "end_utc": self.start + timedelta(hours=3)}]
    def check(self, **changes):
        args = dict(principal=self.manager, shifts=self.shifts, window_start=self.start,
                    window_end=self.start + timedelta(hours=3), minimums={"bar": 2})
        args.update(changes)
        return minimum_station_coverage(**args)
    def test_shortfalls_and_presence_disclaimer(self):
        result = self.check()
        self.assertEqual(result["actual_presence"], "unknown")
        self.assertEqual([(r["scheduled"], r["required"]) for r in result["stations"][0]["shortfalls"]], [(1, 2), (1, 2)])
    def test_other_venue_not_counted(self):
        other = dict(self.shifts[1], venue_id="b")
        self.assertTrue(all(g["scheduled"] < 2 for g in self.check(shifts=[self.shifts[0], other])["stations"][0]["shortfalls"]))
    def test_staff_denied(self):
        with self.assertRaises(PermissionError):
            self.check(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="a"))
    def test_invalid_threshold_denied(self):
        with self.assertRaises(ValueError):
            self.check(minimums={"bar": True})
    def test_duplicate_shift_denied(self):
        with self.assertRaises(ValueError):
            self.check(shifts=self.shifts + [self.shifts[0]])
    def test_bad_window_denied(self):
        with self.assertRaises(ValueError):
            self.check(window_end=self.start + timedelta(days=8))

if __name__ == "__main__":
    unittest.main()
