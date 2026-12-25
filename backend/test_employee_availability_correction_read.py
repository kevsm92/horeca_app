import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.employee_availability_correction_read import employee_availability_correction_requests

ROOT = Path(__file__).parent


class EmployeeAvailabilityCorrectionReadTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        root = ROOT / "migrations"
        for migration in (
            "2026-12-10_staff_identity.sql",
            "2026-12-24_recurring_weekly_availability.sql",
            "2026-12-25_availability_correction_requests.sql",
        ):
            self.db.executescript((root / migration).read_text())
        self.db.executemany(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            [
                ("staff-a", "venue-a", "Fictional employee A", "active", "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
                ("staff-b", "venue-a", "Fictional employee B", "active", "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
                ("staff-a-venue-b", "venue-b", "Fictional employee A other venue", "active", "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
            ],
        )
        for venue, pref, employee in (("venue-a", "pref-a", "staff-a"), ("venue-a", "pref-b", "staff-b"), ("venue-b", "pref-c", "staff-a-venue-b")):
            self.db.execute(
                """INSERT INTO staff_weekly_availability_preference
                   (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                    timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (venue, pref, employee, 1, "09:00", "17:00", "Europe/Brussels",
                 "2027-01-04", None, "Preferred", "active", 3,
                 "2026-12-25T09:00:00Z", "2026-12-25T09:00:00Z"),
            )
        self.db.executemany(
            """INSERT INTO staff_weekly_availability_correction_request
               (venue_id,request_id,preference_id,employee_id,requested_by,requested_local_start,
                requested_local_end,reason,base_revision,status,created_at_utc,
                reviewed_at_utc,review_note,reviewed_by)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            [
                ("venue-a", "req-old", "pref-a", "staff-a", "staff-a", "10:00", "18:00",
                 "Old availability change", 2, "rejected", "2026-12-24T10:00:00Z",
                 "2026-12-24T11:00:00Z", "Please discuss another window", "manager-a"),
                ("venue-a", "req-new", "pref-a", "staff-a", "staff-a", "11:00", "19:00",
                 "New availability change", 3, "pending", "2026-12-25T10:00:00Z",
                 None, None, None),
                ("venue-a", "req-other", "pref-b", "staff-b", "staff-b", "09:00", "17:00",
                 "Other employee", 1, "pending", "2026-12-25T12:00:00Z", None, None, None),
                ("venue-b", "req-foreign", "pref-c", "staff-a-venue-b", "staff-a-venue-b", "09:00", "17:00",
                 "Other venue", 1, "pending", "2026-12-25T13:00:00Z", None, None, None),
            ],
        )
        self.db.commit()
        self.employee = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")

    def tearDown(self):
        self.db.close()

    def test_returns_only_own_requests_newest_first_and_exposes_decision(self):
        result = employee_availability_correction_requests(db=self.db, principal=self.employee)
        self.assertEqual(result["data_scope"], "own_availability_correction_requests_only")
        self.assertEqual(result["semantics"], "manager_decision_does_not_apply_preference")
        self.assertEqual([r["request_id"] for r in result["requests"]], ["req-new", "req-old"])
        self.assertEqual(result["requests"][1]["status"], "rejected")
        self.assertEqual(result["requests"][1]["review_note"], "Please discuss another window")
        self.assertNotIn("reviewed_by", result["requests"][1])
        self.assertNotIn("venue_id", result["requests"][1])
        self.assertNotIn("employee_id", result["requests"][1])

    def test_venue_and_employee_scope_are_enforced_by_query(self):
        own_ids = {row["request_id"] for row in employee_availability_correction_requests(
            db=self.db, principal=self.employee, limit=100)["requests"]}
        self.assertEqual(own_ids, {"req-old", "req-new"})
        colleague = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-b")
        self.assertEqual([row["request_id"] for row in employee_availability_correction_requests(
            db=self.db, principal=colleague)["requests"]], ["req-other"])
        other = SimpleNamespace(authenticated=True, venue_id="venue-b", staff_id="staff-a-venue-b")
        self.assertEqual(employee_availability_correction_requests(
            db=self.db, principal=other)["requests"][0]["request_id"], "req-foreign")

    def test_auth_identity_and_limit_are_validated(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a"),
            SimpleNamespace(authenticated=True, venue_id=None, staff_id="staff-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None),
        ):
            with self.assertRaises(PermissionError):
                employee_availability_correction_requests(db=self.db, principal=principal)
        for limit in (0, 101, True, "5"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                employee_availability_correction_requests(
                    db=self.db, principal=self.employee, limit=limit)

    def test_empty_result_is_explicit_and_valid(self):
        empty = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="unknown")
        result = employee_availability_correction_requests(db=self.db, principal=empty)
        self.assertEqual(result["requests"], [])


if __name__ == "__main__":
    unittest.main()
