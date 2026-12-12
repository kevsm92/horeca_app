import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from roster_station_capacity import station_capacity_warnings


class CapacityTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
        self.station = [dict(id="bar", venue_id="fictional-a", max_simultaneous_shifts=1)]
        self.t = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)

    def shift(self, id, start, end, venue="fictional-a"):
        return dict(id=id, venue_id=venue, station="bar", start_utc=self.t + timedelta(hours=start),
                    end_utc=self.t + timedelta(hours=end))

    def run_check(self, shifts, **kwargs):
        return station_capacity_warnings(principal=kwargs.get("principal", self.manager),
                                         shifts=shifts, stations=kwargs.get("stations", self.station))

    def test_overlap_and_half_open_boundaries(self):
        result = self.run_check([self.shift("a", 0, 3), self.shift("b", 2, 4)])
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["warnings"][0]["start_utc"], (self.t + timedelta(hours=2)).isoformat())
        self.assertEqual(result["warnings"][0]["end_utc"], (self.t + timedelta(hours=3)).isoformat())
        self.assertEqual(self.run_check([self.shift("a", 0, 2), self.shift("b", 2, 4)])["warnings"], [])
        self.assertEqual(result["source"], "scheduled_shifts_only")

    def test_authorization_and_tenant(self):
        for principal in (SimpleNamespace(authenticated=False, role="manager", venue_id="fictional-a"),
                          SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a")):
            with self.assertRaises(PermissionError):
                self.run_check([], principal=principal)
        with self.assertRaises(ValueError):
            self.run_check([self.shift("foreign", 0, 1, "fictional-b")])
        with self.assertRaises(ValueError):
            self.run_check([], stations=[dict(self.station[0], venue_id="fictional-b")])

    def test_bad_capacity_duplicate_and_naive_time(self):
        with self.assertRaises(ValueError):
            self.run_check([], stations=[dict(self.station[0], max_simultaneous_shifts=True)])
        with self.assertRaises(ValueError):
            self.run_check([self.shift("a", 0, 2), self.shift("a", 2, 4)])
        with self.assertRaises(ValueError):
            self.run_check([dict(self.shift("a", 0, 2), start_utc=self.t.replace(tzinfo=None))])


if __name__ == "__main__":
    unittest.main()
