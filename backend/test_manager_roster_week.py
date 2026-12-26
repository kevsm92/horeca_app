import unittest
from datetime import date, datetime
from manager_roster_week import project_week


def shift(id, venue, start, end):
    return dict(id=id, venue_id=venue, staff_id="fictional-1", station="bar",
                starts_at=datetime.fromisoformat(start), ends_at=datetime.fromisoformat(end), status="draft")


class RosterWeekTests(unittest.TestCase):
    def test_tenant_filter_and_cross_midnight_overlap(self):
        shifts = [shift("a", "v1", "2026-11-29T23:00:00+00:00", "2026-11-30T01:00:00+00:00"),
                  shift("b", "v2", "2026-11-30T09:00:00+00:00", "2026-11-30T12:00:00+00:00")]
        result = project_week(shifts, venue_id="v1", monday=date(2026, 11, 30), venue_timezone="Europe/Brussels")
        self.assertEqual([x["id"] for x in result["shifts"]], ["a"])
        self.assertEqual(result["shifts"][0]["attendance"], "unknown")

    def test_end_exclusive_and_invalid_week(self):
        s = shift("end", "v1", "2026-12-06T23:00:00+00:00", "2026-12-07T01:00:00+00:00")
        self.assertEqual(project_week([s], venue_id="v1", monday=date(2026, 11, 30), venue_timezone="Europe/Brussels")["shifts"], [])
        with self.assertRaises(ValueError):
            project_week([], venue_id="v1", monday=date(2026, 12, 1), venue_timezone="Europe/Brussels")

    def test_reject_naive_and_reversed(self):
        s = shift("bad", "v1", "2026-12-01T10:00:00", "2026-12-01T09:00:00")
        with self.assertRaises(ValueError):
            project_week([s], venue_id="v1", monday=date(2026, 11, 30), venue_timezone="Europe/Brussels")


    def test_dst_fallback_chronological_order_not_lexical_offset_order(self):
        shifts = [shift("later", "v1", "2026-10-25T02:15:00+01:00", "2026-10-25T03:00:00+01:00"),
                  shift("earlier", "v1", "2026-10-25T02:45:00+02:00", "2026-10-25T03:00:00+02:00")]
        result = project_week(shifts, venue_id="v1", monday=date(2026, 10, 19), venue_timezone="Europe/Brussels")
        self.assertEqual([s["id"] for s in result["shifts"]], ["earlier", "later"])

    def test_duplicate_shift_ids_rejected_within_venue(self):
        s = shift("same", "v1", "2026-12-01T10:00:00+01:00", "2026-12-01T11:00:00+01:00")
        with self.assertRaises(ValueError):
            project_week([s, s], venue_id="v1", monday=date(2026, 11, 30), venue_timezone="Europe/Brussels")

    def test_reject_invalid_monday_type(self):
        with self.assertRaises(ValueError):
            project_week([], venue_id="v1", monday=datetime(2026, 11, 30), venue_timezone="Europe/Brussels")


if __name__ == "__main__":
    unittest.main()
