import unittest
from datetime import datetime
from types import SimpleNamespace
from roster_overnight_summary import overnight_shift_summary


class OvernightSummaryTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")

    def shift(self, sid, start, end, venue="fictional-a"):
        return {"id": sid, "venue_id": venue, "station": "kitchen",
                "start_utc": datetime.fromisoformat(start), "end_utc": datetime.fromisoformat(end)}

    def test_midnight_and_tenant_isolation(self):
        shifts = [self.shift("a", "2026-12-01T20:00:00+00:00", "2026-12-02T01:00:00+00:00"),
                  self.shift("b", "2026-12-01T09:00:00+00:00", "2026-12-01T11:00:00+00:00"),
                  self.shift("c", "2026-12-01T20:00:00+00:00", "2026-12-02T01:00:00+00:00", "fictional-b")]
        result = overnight_shift_summary(principal=self.manager, shifts=shifts)
        self.assertEqual(result["overnight_scheduled_shifts"], 1)
        self.assertEqual(result["actual_presence"], "unknown")

    def test_dst_local_dates(self):
        shift = self.shift("dst", "2027-03-27T22:30:00+00:00", "2027-03-28T01:30:00+00:00")
        self.assertEqual(overnight_shift_summary(principal=self.manager, shifts=[shift])["overnight_scheduled_shifts"], 1)

    def test_access_and_invalid(self):
        with self.assertRaises(PermissionError):
            overnight_shift_summary(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"), shifts=[])
        bad = self.shift("a", "2026-12-01T20:00:00+00:00", "2026-12-01T19:00:00+00:00")
        with self.assertRaises(ValueError):
            overnight_shift_summary(principal=self.manager, shifts=[bad])
        valid = self.shift("a", "2026-12-01T20:00:00+00:00", "2026-12-02T01:00:00+00:00")
        with self.assertRaises(ValueError):
            overnight_shift_summary(principal=self.manager, shifts=[valid, valid])


if __name__ == "__main__":
    unittest.main()
