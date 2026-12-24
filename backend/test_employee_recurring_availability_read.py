import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.employee_recurring_availability_read import employee_recurring_availability


ROOT = Path(__file__).parent


class EmployeeRecurringAvailabilityReadTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript((ROOT / "migrations/2026-12-10_staff_identity.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-24_recurring_weekly_availability.sql").read_text())
        self.db.executemany(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            [
                ("staff-a", "venue-a", "Fictional employee A", "active",
                 "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
                ("staff-b", "venue-a", "Fictional employee B", "active",
                 "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
                ("staff-a", "venue-b", "Fictional employee A other venue", "active",
                 "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
            ],
        )
        self.db.execute(
            """INSERT INTO staff_weekly_availability_preference
               (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("venue-a", "pref-own", "staff-a", 0, "09:00", "17:00",
             "Europe/Brussels", "2027-01-04", None, "Preferred", "active", 2,
             "2026-12-24T10:00:00Z", "2026-12-24T11:00:00Z"),
        )
        self.db.execute(
            """INSERT INTO staff_weekly_availability_preference
               (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("venue-a", "pref-other", "staff-b", 1, "10:00", "12:00",
             "Europe/Brussels", "2027-01-05", None, "Other employee", "active", 1,
             "2026-12-24T10:00:00Z", "2026-12-24T10:00:00Z"),
        )
        self.db.execute(
            """INSERT INTO staff_weekly_availability_preference
               (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("venue-b", "pref-foreign", "staff-a", 2, "11:00", "13:00",
             "Europe/Brussels", "2027-01-06", None, "Foreign venue", "active", 1,
             "2026-12-24T10:00:00Z", "2026-12-24T10:00:00Z"),
        )
        self.db.commit()
        self.principal = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")

    def tearDown(self):
        self.db.close()

    def test_returns_only_own_venue_rows_and_allowlisted_fields(self):
        result = employee_recurring_availability(db=self.db, principal=self.principal)
        self.assertEqual(result["data_scope"], "own_recurring_preferences_only")
        self.assertEqual(result["semantics"], "advisory_not_shift_or_attendance")
        self.assertEqual(set(result), {"preferences", "data_scope", "semantics"})
        self.assertEqual(len(result["preferences"]), 1)
        item = result["preferences"][0]
        self.assertEqual(item["preference_id"], "pref-own")
        self.assertEqual(item["revision"], 2)
        self.assertEqual(item["local_start"], "09:00")
        self.assertEqual(item["timezone_name"], "Europe/Brussels")
        self.assertNotIn("actor_id", item)
        self.assertNotIn("created_at_utc", item)
        self.assertNotIn("updated_at_utc", item)

    def test_revoked_preference_remains_distinguishable(self):
        self.db.execute(
            "UPDATE staff_weekly_availability_preference SET status='revoked' WHERE venue_id='venue-a' AND preference_id='pref-own'"
        )
        result = employee_recurring_availability(db=self.db, principal=self.principal)
        self.assertEqual(result["preferences"][0]["status"], "revoked")

    def test_empty_collection_is_valid(self):
        principal = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-b")
        result = employee_recurring_availability(db=self.db, principal=principal)
        self.assertEqual(result["preferences"], [])

    def test_rejects_unauthenticated_or_missing_trusted_identity(self):
        with self.assertRaisesRegex(PermissionError, "authentication"):
            employee_recurring_availability(
                db=self.db, principal=SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a")
            )
        with self.assertRaisesRegex(PermissionError, "venue"):
            employee_recurring_availability(
                db=self.db, principal=SimpleNamespace(authenticated=True, venue_id=None, staff_id="staff-a")
            )
        with self.assertRaisesRegex(PermissionError, "employee"):
            employee_recurring_availability(
                db=self.db, principal=SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None)
            )


if __name__ == "__main__":
    unittest.main()
