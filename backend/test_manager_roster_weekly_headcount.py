import unittest
from datetime import date, datetime
from types import SimpleNamespace
from manager_roster_weekly_headcount import weekly_scheduled_headcount

P = SimpleNamespace(authenticated=True, role="manager", venue_id="a")
def shift(sid, staff, start, end, venue="a"):
    return {"id": sid, "staff_id": staff, "venue_id": venue, "start_utc": datetime.fromisoformat(start), "end_utc": datetime.fromisoformat(end)}

class WeeklyHeadcountTests(unittest.TestCase):
    def test_deduplicates_and_filters_tenant_and_week(self):
        shifts = [shift("1", "x", "2026-11-29T23:30+00:00", "2026-11-30T02:00+00:00"),
                  shift("2", "x", "2026-12-01T10:00+00:00", "2026-12-01T12:00+00:00"),
                  shift("3", "y", "2026-12-06T22:30+00:00", "2026-12-07T01:00+00:00"),
                  shift("4", "z", "2026-12-01T10:00+00:00", "2026-12-01T12:00+00:00", "b"),
                  shift("5", "w", "2026-12-08T10:00+00:00", "2026-12-08T12:00+00:00")]
        result = weekly_scheduled_headcount(principal=P, shifts=shifts, monday=date(2026, 11, 30))
        self.assertEqual(result["scheduled_unique_staff"], 2)
        self.assertEqual(result["actual_presence"], "unknown")
        self.assertFalse(result["is_live"])
    def test_access_denied(self):
        with self.assertRaises(PermissionError):
            weekly_scheduled_headcount(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="a"), shifts=[], monday=date(2026,11,30))
    def test_duplicate_and_naive_rejected(self):
        s = shift("1", "x", "2026-12-01T10:00+00:00", "2026-12-01T12:00+00:00")
        with self.assertRaises(ValueError):
            weekly_scheduled_headcount(principal=P, shifts=[s,s], monday=date(2026,11,30))
        s["start_utc"] = datetime(2026,12,1,10)
        with self.assertRaises(ValueError):
            weekly_scheduled_headcount(principal=P, shifts=[s], monday=date(2026,11,30))

if __name__ == "__main__": unittest.main()
