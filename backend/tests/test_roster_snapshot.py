"""Synthetic focused tests: python -m unittest discover -s backend/tests -p 'test_roster_snapshot.py'"""
import sys
import unittest
from pathlib import Path
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from roster_snapshot import weekly_snapshot

B = ZoneInfo("Europe/Brussels")

class RosterSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.shift = dict(venue_id="a", shift_id="s", staff_id="fictional-1", station_id="bar",
                          starts_at=datetime(2026, 12, 1, 10, tzinfo=B),
                          ends_at=datetime(2026, 12, 1, 18, tzinfo=B))
        self.now = datetime(2026, 12, 1, 14, tzinfo=B)

    def read(self, shifts=None, punches=()):
        return weekly_snapshot(venue_id="a", week_start=date(2026, 11, 30),
                               as_of=self.now, shifts=[self.shift] if shifts is None else shifts,
                               punches=punches)

    def event(self, kind, hour, venue="a"):
        return dict(venue_id=venue, shift_id="s", event_id=f"{kind}-{hour}",
                    kind=kind, occurred_at=datetime(2026, 12, 1, hour, tzinfo=B))

    def test_schedule_not_presence(self):
        row = self.read()["shifts"][0]
        self.assertFalse(row["clocked_in"])
        self.assertEqual(row["presence_source"], "none")

    def test_in_then_out(self):
        self.assertTrue(self.read(punches=[self.event("in", 11)])["shifts"][0]["clocked_in"])
        self.assertFalse(self.read(punches=[self.event("in", 11), self.event("out", 12)])["shifts"][0]["clocked_in"])

    def test_venue_and_future_punches_ignored(self):
        foreign = dict(self.shift, venue_id="b", shift_id="other")
        result = self.read(shifts=[foreign, self.shift],
                           punches=[self.event("in", 11, "b"), self.event("in", 15)])
        self.assertEqual(len(result["shifts"]), 1)
        self.assertFalse(result["shifts"][0]["clocked_in"])

    def test_reject_invalid_week_and_naive_time(self):
        with self.assertRaises(ValueError):
            weekly_snapshot(venue_id="a", week_start=date(2026, 12, 1),
                            as_of=self.now, shifts=[], punches=[])
        with self.assertRaises(ValueError):
            self.read(shifts=[dict(self.shift, starts_at=datetime(2026, 12, 1, 10))])

    def test_dst_overnight_local_start(self):
        shift = dict(self.shift, starts_at=datetime(2027, 3, 28, 23, tzinfo=B),
                     ends_at=datetime(2027, 3, 29, 2, tzinfo=B))
        result = weekly_snapshot(venue_id="a", week_start=date(2027, 3, 22),
                                 as_of=datetime(2027, 3, 29, tzinfo=timezone.utc),
                                 shifts=[shift], punches=[])
        self.assertEqual(len(result["shifts"]), 1)

    def test_reject_bad_event(self):
        with self.assertRaises(ValueError):
            self.read(punches=[dict(self.event("in", 11), kind="unknown")])

if __name__ == "__main__":
    unittest.main()
