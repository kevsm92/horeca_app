import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.employee_recurring_availability_history import employee_recurring_availability_history


ROOT = Path(__file__).parent


class EmployeeRecurringAvailabilityHistoryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript((ROOT / "migrations/2026-12-10_staff_identity.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-24_recurring_weekly_availability.sql").read_text())
        self.db.executemany(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            [
                ("staff-a", "venue-a", "Fictional employee A", "active", "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
                ("staff-b", "venue-a", "Fictional employee B", "active", "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
                ("staff-a", "venue-b", "Fictional employee A other venue", "active", "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
            ],
        )
        self.db.execute(
            """INSERT INTO staff_weekly_availability_preference
               (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("venue-a", "pref-own", "staff-a", 0, "09:00", "17:00", "Europe/Brussels",
             "2027-01-04", None, "Preferred", "active", 2, "2026-12-24T10:00:00Z", "2026-12-24T11:00:00Z"),
        )
        self.db.executemany(
            """INSERT INTO staff_weekly_availability_audit
               (event_id,venue_id,preference_id,employee_id,actor_id,action,
                previous_revision,revision,recorded_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            [
                ("evt-1", "venue-a", "pref-own", "staff-a", "staff-a", "created", None, 1, "2026-12-24T10:00:00Z"),
                ("evt-2", "venue-a", "pref-own", "staff-a", "manager-a", "revised", 1, 2, "2026-12-24T11:00:00Z"),
            ],
        )
        self.db.execute(
            """INSERT INTO staff_weekly_availability_preference
               (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("venue-a", "pref-other", "staff-b", 1, "10:00", "12:00", "Europe/Brussels",
             "2027-01-05", None, "Other employee", "active", 1, "2026-12-24T10:00:00Z", "2026-12-24T10:00:00Z"),
        )
        self.db.execute(
            """INSERT INTO staff_weekly_availability_audit
               (event_id,venue_id,preference_id,employee_id,actor_id,action,
                previous_revision,revision,recorded_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            ("evt-3", "venue-a", "pref-other", "staff-b", "staff-b", "created", None, 1, "2026-12-24T10:00:00Z"),
        )
        self.db.commit()
        self.principal = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")

    def tearDown(self):
        self.db.close()

    def test_returns_own_preference_history_in_revision_order(self):
        result = employee_recurring_availability_history(
            db=self.db, principal=self.principal, preference_id="pref-own")
        self.assertEqual(result["data_scope"], "own_preference_audit_only")
        self.assertEqual(result["semantics"], "advisory_not_shift_or_attendance")
        self.assertEqual(set(result), {"preference_id", "events", "data_scope", "semantics"})
        self.assertNotIn("venue_id", result)
        self.assertNotIn("employee_id", result)
        self.assertEqual([event["revision"] for event in result["events"]], [1, 2])
        self.assertEqual([event["action"] for event in result["events"]], ["created", "revised"])
        self.assertEqual(result["events"][1]["actor_id"], "manager-a")
        self.assertNotIn("label", result["events"][0])
        self.assertNotIn("staff_name", result["events"][0])

    def test_other_employee_and_other_venue_history_are_not_visible(self):
        self.assertEqual(employee_recurring_availability_history(
            db=self.db, principal=self.principal, preference_id="pref-other")["events"], [])
        other_venue = SimpleNamespace(authenticated=True, venue_id="venue-b", staff_id="staff-a")
        self.assertEqual(employee_recurring_availability_history(
            db=self.db, principal=other_venue, preference_id="pref-own")["events"], [])

    def test_rejects_missing_identity_and_invalid_limits(self):
        unauthenticated = SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a")
        with self.assertRaisesRegex(PermissionError, "authentication"):
            employee_recurring_availability_history(db=self.db, principal=unauthenticated, preference_id="pref-own")
        missing = SimpleNamespace(authenticated=True, venue_id=None, staff_id="staff-a")
        with self.assertRaisesRegex(PermissionError, "venue"):
            employee_recurring_availability_history(db=self.db, principal=missing, preference_id="pref-own")
        for value in (0, 101, True, "10"):
            with self.subTest(limit=value), self.assertRaises(ValueError):
                employee_recurring_availability_history(
                    db=self.db, principal=self.principal, preference_id="pref-own", limit=value)

    def test_empty_history_is_a_valid_result(self):
        result = employee_recurring_availability_history(
            db=self.db, principal=self.principal, preference_id="not-owned")
        self.assertEqual(result["events"], [])


if __name__ == "__main__":
    unittest.main()
