import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.employee_availability_request_read import list_own_availability_requests

ROOT = Path(__file__).parent


class EmployeeAvailabilityRequestReadTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        for name in (
            "2026-12-10_staff_identity.sql",
            "2026-12-22_staff_availability_requests.sql",
            "2026-12-22b_availability_exact_intervals.sql",
        ):
            self.db.executescript((ROOT / "migrations" / name).read_text())
        for staff_id, venue_id, name in (
            ("staff-a", "venue-a", "Synthetic A"),
            ("staff-b", "venue-a", "Synthetic B"),
            ("staff-c", "venue-b", "Synthetic C"),
        ):
            self.db.execute(
                "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
                (staff_id, venue_id, name, "active",
                 "2026-12-27T00:00:00Z", "2026-12-27T00:00:00Z"),
            )
        rows = (
            ("req-a1", "venue-a", "staff-a", "unavailable", "2027-01-04", "2027-01-04",
             "Europe/Brussels", "pending", 1, "2026-12-26T10:00:00Z", "2026-12-26T10:00:00Z",
             "2027-01-04T08:00:00Z", "2027-01-04T16:00:00Z"),
            ("req-a2", "venue-a", "staff-a", "available", "2027-01-05", "2027-01-05",
             "Europe/Brussels", "accepted", 2, "2026-12-27T10:00:00Z", "2026-12-27T11:00:00Z",
             "2027-01-05T08:00:00Z", "2027-01-05T16:00:00Z"),
            ("req-b1", "venue-a", "staff-b", "unavailable", "2027-01-06", "2027-01-06",
             "Europe/Brussels", "pending", 1, "2026-12-27T12:00:00Z", "2026-12-27T12:00:00Z",
             "2027-01-06T08:00:00Z", "2027-01-06T16:00:00Z"),
            ("req-c1", "venue-b", "staff-c", "unavailable", "2027-01-07", "2027-01-07",
             "Europe/Brussels", "pending", 1, "2026-12-27T13:00:00Z", "2026-12-27T13:00:00Z",
             "2027-01-07T08:00:00Z", "2027-01-07T16:00:00Z"),
        )
        self.db.executemany(
            """INSERT INTO staff_availability_request
               (request_id,venue_id,staff_member_id,kind,effective_from,effective_until,
                timezone,status,revision,created_at_utc,updated_at_utc,starts_at_utc,ends_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            rows,
        )
        self.db.commit()
        self.employee = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")

    def tearDown(self):
        self.db.close()

    def test_only_own_requests_are_returned_newest_first(self):
        result = list_own_availability_requests(db=self.db, principal=self.employee)
        self.assertEqual([x["request_id"] for x in result["items"]], ["req-a2", "req-a1"])
        self.assertEqual([x["status"] for x in result["items"]], ["accepted", "pending"])
        self.assertEqual(result["scope"], "own_availability_requests")
        self.assertIn("not attendance", result["data_semantics"])

    def test_foreign_employee_and_venue_rows_are_not_disclosed(self):
        result = list_own_availability_requests(db=self.db, principal=self.employee)
        serialized = repr(result)
        self.assertNotIn("req-b1", serialized)
        self.assertNotIn("req-c1", serialized)
        foreign = SimpleNamespace(authenticated=True, venue_id="venue-b", staff_id="staff-a")
        self.assertEqual(list_own_availability_requests(db=self.db, principal=foreign)["items"], [])

    def test_authentication_and_trusted_identity_fail_closed(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a"),
            SimpleNamespace(authenticated=True, venue_id=None, staff_id="staff-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None),
        ):
            with self.assertRaises(PermissionError):
                list_own_availability_requests(db=self.db, principal=principal)

    def test_limit_is_bounded_and_boolean_is_not_an_integer(self):
        for limit in (0, 101, True, 1.5, "10"):
            with self.assertRaises(ValueError):
                list_own_availability_requests(db=self.db, principal=self.employee, limit=limit)
        self.assertEqual(
            list_own_availability_requests(db=self.db, principal=self.employee, limit=1)["count"], 1
        )


if __name__ == "__main__":
    unittest.main()
