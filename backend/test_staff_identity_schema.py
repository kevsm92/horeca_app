import sqlite3
import unittest
from pathlib import Path


MIGRATION = Path(__file__).with_name("migrations") / "2026-12-10_staff_identity.sql"


class StaffIdentitySchemaTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(MIGRATION.read_text(encoding="utf-8"))
        self.db.execute(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            ("staff-a", "venue-a", "Fictional Staff A", "active", "2026-12-10T12:00:00Z", "2026-12-10T12:00:00Z"),
        )

    def tearDown(self):
        self.db.close()

    def test_login_is_venue_scoped_and_duplicate_is_rejected(self):
        row = ("login-a", "staff-a", "venue-a", "staff@example.invalid", "$argon2id$" + "x" * 30, 1, None, "2026-12-10T12:00:00Z")
        self.db.execute("INSERT INTO staff_login VALUES (?,?,?,?,?,?,?,?)", row)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO staff_login VALUES (?,?,?,?,?,?,?,?)", ("login-b", "staff-a", "venue-a", "staff@example.invalid", "$argon2id$" + "y" * 30, 1, None, "2026-12-10T12:00:00Z"))

    def test_cross_venue_membership_reference_is_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO staff_login VALUES (?,?,?,?,?,?,?,?)", ("login-x", "staff-a", "venue-b", "other@example.invalid", "$argon2id$" + "x" * 30, 1, None, "2026-12-10T12:00:00Z"))

    def test_active_role_is_unique_and_can_be_regranted_after_revocation(self):
        self.db.execute("INSERT INTO staff_role_grant VALUES (?,?,?,?,?,?,?,?)", ("grant-a", "staff-a", "venue-a", "staff", "manager-a", "2026-12-10T12:00:00Z", None, None))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO staff_role_grant VALUES (?,?,?,?,?,?,?,?)", ("grant-b", "staff-a", "venue-a", "staff", "manager-a", "2026-12-10T12:01:00Z", None, None))
        self.db.execute("UPDATE staff_role_grant SET revoked_at_utc=? WHERE staff_role_grant_id=?", ("2026-12-10T12:02:00Z", "grant-a"))
        self.db.execute("INSERT INTO staff_role_grant VALUES (?,?,?,?,?,?,?,?)", ("grant-c", "staff-a", "venue-a", "staff", "manager-a", "2026-12-10T12:03:00Z", None, None))

    def test_audit_is_append_only_and_subject_must_belong_to_venue(self):
        self.db.execute("INSERT INTO staff_audit_event VALUES (?,?,?,?,?,?,?,?)", ("event-a", "venue-a", "manager-a", "staff-a", "onboarded", "2026-12-10T12:00:00Z", "request-a", "{}"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE staff_audit_event SET action='offboarded' WHERE event_id='event-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO staff_audit_event VALUES (?,?,?,?,?,?,?,?)", ("event-b", "venue-b", "manager-b", "staff-a", "onboarded", "2026-12-10T12:00:00Z", "request-b", "{}"))


if __name__ == "__main__":
    unittest.main()
