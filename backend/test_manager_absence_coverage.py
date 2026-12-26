import unittest
from types import SimpleNamespace
from backend.manager_absence_coverage import manager_absence_coverage


class ManagerAbsenceCoverageTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="v1")
        self.records = [
            {"venue_id": "v1", "staff_id": "s1", "absence_id": "a1",
             "start_date": "2026-12-20", "end_date": "2026-12-27",
             "status": "approved", "revision": 2, "category": "sick_leave",
             "diagnosis": "must never leak", "administrative_note": "restricted"},
            {"venue_id": "v1", "staff_id": "s2", "absence_id": "a2",
             "start_date": "2026-12-28", "end_date": "2026-12-29",
             "status": "pending_review", "revision": 1},
            {"venue_id": "v2", "staff_id": "s1", "absence_id": "a3",
             "start_date": "2026-12-25", "end_date": "2026-12-30",
             "status": "approved", "revision": 1},
            {"venue_id": "v1", "staff_id": "s3", "absence_id": "a4",
             "start_date": "2026-12-01", "end_date": "2026-12-05",
             "status": "approved", "revision": 1},
        ]

    def call_projection(self, **changes):
        args = dict(principal=self.manager, records=self.records,
                    start_date="2026-12-26", end_date="2026-12-31")
        args.update(changes)
        return manager_absence_coverage(**args)

    def test_only_overlapping_same_venue_records_are_returned(self):
        result = self.call_projection()
        self.assertEqual([r["absence_id"] for r in result["absences"]], ["a1", "a2"])
        self.assertEqual(result["data_scope"], "manager_venue_absence_coverage_no_health_detail")

    def test_sensitive_category_notes_and_medical_fields_are_excluded(self):
        row = self.call_projection()["absences"][0]
        self.assertEqual(set(row), {"absence_id", "staff_id", "start_date",
                                    "end_date", "status", "revision"})
        self.assertNotIn("diagnosis", str(row))
        self.assertNotIn("sick_leave", str(row))

    def test_non_manager_and_unauthenticated_are_denied(self):
        for principal in (
            SimpleNamespace(authenticated=False, role="manager", venue_id="v1"),
            SimpleNamespace(authenticated=True, role="staff", venue_id="v1"),
        ):
            with self.assertRaises(PermissionError):
                self.call_projection(principal=principal)

    def test_missing_trusted_venue_is_denied(self):
        with self.assertRaises(PermissionError):
            self.call_projection(principal=SimpleNamespace(
                authenticated=True, role="manager", venue_id=None))

    def test_invalid_or_reversed_or_oversized_window_is_rejected(self):
        for changes in (
            {"start_date": "26/12/2026"},
            {"start_date": "2026-12-31", "end_date": "2026-12-26"},
            {"start_date": "2026-01-01", "end_date": "2026-02-01"},
        ):
            with self.assertRaises(ValueError):
                self.call_projection(**changes)

    def test_bad_matching_record_fails_closed(self):
        bad = [dict(self.records[0], end_date="2026-12-01")]
        with self.assertRaises(ValueError):
            self.call_projection(records=bad)

    def test_limit_is_bounded_and_deterministic(self):
        self.assertEqual(len(self.call_projection(limit=1)["absences"]), 1)
        with self.assertRaises(ValueError):
            self.call_projection(limit=501)


if __name__ == "__main__":
    unittest.main()
