import unittest
from types import SimpleNamespace

from backend.staff_absence_status import employee_absence_status


class EmployeeAbsenceStatusTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="staff-a"
        )
        self.records = [
            {
                "venue_id": "venue-a", "staff_id": "staff-a", "absence_id": "a1",
                "start_date": "2026-12-24", "end_date": "2026-12-25",
                "status": "pending_review", "created_at_utc": "2026-12-25T10:00:00Z",
                "revision": 1, "diagnosis": "must not leak", "category": "sick_leave",
                "administrative_note": "restricted",
            },
            {
                "venue_id": "venue-b", "staff_id": "staff-a", "absence_id": "a2",
                "start_date": "2026-12-24", "end_date": "2026-12-25",
                "status": "approved", "created_at_utc": "2026-12-25T11:00:00Z",
                "revision": 1,
            },
            {
                "venue_id": "venue-a", "staff_id": "staff-b", "absence_id": "a3",
                "start_date": "2026-12-24", "end_date": "2026-12-25",
                "status": "approved", "created_at_utc": "2026-12-25T12:00:00Z",
                "revision": 1,
            },
        ]

    def test_self_and_venue_scope_and_sensitive_field_omission(self):
        result = employee_absence_status(principal=self.principal, records=self.records)
        self.assertEqual([row["absence_id"] for row in result["absences"]], ["a1"])
        self.assertEqual(
            set(result["absences"][0]),
            {"absence_id", "start_date", "end_date", "status", "created_at_utc", "revision"},
        )
        self.assertEqual(result["data_scope"], "own_absence_status_only")

    def test_unauthenticated_principal_is_rejected(self):
        principal = SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a")
        with self.assertRaises(PermissionError):
            employee_absence_status(principal=principal, records=self.records)

    def test_missing_trusted_venue_is_rejected(self):
        principal = SimpleNamespace(authenticated=True, venue_id=None, staff_id="staff-a")
        with self.assertRaises(PermissionError):
            employee_absence_status(principal=principal, records=self.records)

    def test_reversed_date_interval_is_rejected(self):
        bad = [dict(self.records[0], start_date="2026-12-26", end_date="2026-12-25")]
        with self.assertRaises(ValueError):
            employee_absence_status(principal=self.principal, records=bad)

    def test_unknown_status_is_rejected(self):
        bad = [dict(self.records[0], status="disciplinary")]
        with self.assertRaises(ValueError):
            employee_absence_status(principal=self.principal, records=bad)

    def test_limit_is_bounded(self):
        with self.assertRaises(ValueError):
            employee_absence_status(principal=self.principal, records=self.records, limit=101)


if __name__ == "__main__":
    unittest.main()
