"""Focused synthetic tests for manager station handoff preview."""
import unittest
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from roster_station_handoffs import station_handoff_gaps


class StationHandoffTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="a")
        self.monday = date(2026, 11, 23)
        self.start = datetime(2026, 11, 23, 8, tzinfo=timezone.utc)

    def shift(self, ident, start, end, venue="a", station="bar"):
        return dict(id=ident, venue_id=venue, station=station, start_utc=start, end_utc=end)

    def preview(self, shifts, principal=None):
        return station_handoff_gaps(principal=principal or self.manager, shifts=shifts, monday=self.monday)

    def test_gap_and_overlap(self):
        t = self.start
        result = self.preview([self.shift("1", t, t+timedelta(hours=2)),
                               self.shift("2", t+timedelta(hours=1), t+timedelta(hours=3)),
                               self.shift("3", t+timedelta(hours=4), t+timedelta(hours=5))])
        self.assertEqual(result["gaps"][0]["minutes"], 60)
        self.assertEqual(result["actual_presence"], "unknown")
        self.assertEqual(result["coverage_outside_scheduled_span"], "unknown")

    def test_tenant_isolation_and_no_assumed_gap(self):
        t = self.start
        self.assertEqual(self.preview([self.shift("x", t, t+timedelta(hours=1), venue="b")])["gaps"], [])
        self.assertEqual(self.preview([self.shift("x", t, t+timedelta(hours=1))])["gaps"], [])

    def test_rejects_unauthorized_and_bad_timestamps(self):
        with self.assertRaises(PermissionError):
            self.preview([], SimpleNamespace(authenticated=True, role="staff", venue_id="a"))
        with self.assertRaises(ValueError):
            self.preview([self.shift("x", self.start.replace(tzinfo=None), self.start+timedelta(hours=1))])

    def test_duplicate_ids_rejected(self):
        s = self.shift("x", self.start, self.start+timedelta(hours=1))
        with self.assertRaises(ValueError):
            self.preview([s, s])


if __name__ == "__main__":
    unittest.main()
