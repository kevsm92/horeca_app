import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from employee_shift_read import employee_shift_read

UTC = timezone.utc
NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
PRINCIPAL = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="worker-a")
OWN = {"id":"shift-1","venue_id":"venue-a","staff_id":"worker-a","station":"kitchen",
       "start_utc":NOW+timedelta(hours=1),"end_utc":NOW+timedelta(hours=5),"status":"published"}
OTHER = {"id":"shift-2","venue_id":"venue-a","staff_id":"worker-b","station":"bar",
         "start_utc":NOW,"end_utc":NOW+timedelta(hours=2),"status":"published"}
FOREIGN = {**OWN,"id":"shift-3","venue_id":"venue-b"}


def read(**kwargs):
    args = dict(principal=PRINCIPAL, shifts=[OWN, OTHER, FOREIGN],
                start_at=NOW, end_at=NOW+timedelta(days=7), generated_at=NOW)
    args.update(kwargs)
    return employee_shift_read(**args)


class EmployeeShiftReadTests(unittest.TestCase):
    def test_returns_only_own_shift_with_unknown_attendance(self):
        result = read()
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["shifts"][0]["shift_id"], "shift-1")
        self.assertEqual(result["shifts"][0]["attendance"], "unknown")
        self.assertEqual(result["data_scope"], "own_scheduled_shifts_only")

    def test_does_not_disclose_other_worker_or_venue(self):
        result = read()
        self.assertNotIn("worker-a", str(result))
        self.assertNotIn("worker-b", str(result))
        self.assertNotIn("venue-b", str(result))
        self.assertNotIn("staff_id", result["shifts"][0])

    def test_includes_cross_midnight_shift_intersecting_window(self):
        overnight = {**OWN, "start_utc":NOW+timedelta(hours=10),
                     "end_utc":NOW+timedelta(days=1, hours=2)}
        result = read(shifts=[overnight])
        self.assertEqual(result["count"], 1)
        self.assertTrue(result["shifts"][0]["ends_at"].startswith("2026-12-29"))

    def test_excludes_unpublished_shift_revisions(self):
        draft = {**OWN, "status": "draft"}
        withdrawn = {**OWN, "id": "shift-withdrawn", "status": "withdrawn"}
        result = read(shifts=[OWN, draft, withdrawn])
        self.assertEqual(result["count"], 1)
        self.assertEqual([item["shift_id"] for item in result["shifts"]], ["shift-1"])

    def test_excludes_non_intersecting_shifts(self):
        outside = {**OWN, "start_utc":NOW-timedelta(days=3),
                   "end_utc":NOW-timedelta(days=2)}
        self.assertEqual(read(shifts=[outside])["count"], 0)

    def test_requires_authenticated_trusted_employee_and_venue(self):
        principals = (
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="worker-a"),
            SimpleNamespace(authenticated=True, venue_id="", staff_id="worker-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None),
        )
        for principal in principals:
            with self.assertRaises(PermissionError):
                read(principal=principal)

    def test_rejects_naive_times_bad_window_and_boolean_limit(self):
        with self.assertRaises(ValueError):
            read(start_at=datetime(2026, 12, 27, 12))
        with self.assertRaises(ValueError):
            read(end_at=NOW)
        with self.assertRaises(ValueError):
            read(end_at=NOW+timedelta(days=94))
        with self.assertRaises(ValueError):
            read(limit=True)

    def test_rejects_invalid_or_duplicate_own_shift_and_bad_station(self):
        with self.assertRaises(ValueError):
            read(shifts=[OWN, OWN])
        with self.assertRaises(ValueError):
            read(shifts=[{**OWN, "station":""}])
        with self.assertRaises(ValueError):
            read(shifts=[{**OWN, "end_utc":OWN["start_utc"]}])

    def test_does_not_mutate_source_records(self):
        before = dict(OWN)
        read()
        self.assertEqual(OWN, before)


if __name__ == "__main__":
    unittest.main()
