import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).parent
IDENTITY = ROOT / "migrations" / "2026-12-10_staff_identity.sql"
GUARD = ROOT / "migrations" / "2026-12-10_staff_login_activation_guard.sql"


class StaffLoginActivationGuardTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(IDENTITY.read_text(encoding="utf-8"))
        self.db.executescript(GUARD.read_text(encoding="utf-8"))
        for member, state in (("onboard", "onboarding"), ("active", "active"), ("suspended", "suspended")):
            self.db.execute("INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
                (member, "venue-a", member, state, "2026-12-10T12:00:00Z", "2026-12-10T12:00:00Z"))

    def tearDown(self):
        self.db.close()

    def add_login(self, member):
        self.db.execute("INSERT INTO staff_login VALUES (?,?,?,?,?,?,?,?)",
            ("login-" + member, member, "venue-a", member + "@example.invalid", "x" * 60, 1, None, "2026-12-10T12:00:00Z"))

    def test_onboarding_and_suspended_members_cannot_receive_login(self):
        for member in ("onboard", "suspended"):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "requires active membership"):
                self.add_login(member)

    def test_active_member_can_receive_login(self):
        self.add_login("active")
        self.assertEqual(self.db.execute("SELECT count(*) FROM staff_login").fetchone()[0], 1)

    def test_login_must_be_disabled_before_suspension_or_offboarding(self):
        self.add_login("active")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "disable staff login"):
            self.db.execute("UPDATE staff_member SET employment_state='offboarded' WHERE staff_member_id='active'")
        self.db.execute("UPDATE staff_login SET disabled_at_utc='2026-12-10T13:00:00Z' WHERE staff_member_id='active'")
        self.db.execute("UPDATE staff_member SET employment_state='offboarded' WHERE staff_member_id='active'")
        self.assertEqual(self.db.execute("SELECT employment_state FROM staff_member WHERE staff_member_id='active'").fetchone()[0], "offboarded")

    def test_disabled_login_cannot_be_reenabled_after_suspension(self):
        self.add_login("active")
        self.db.execute("UPDATE staff_login SET disabled_at_utc='2026-12-10T13:00:00Z' WHERE staff_member_id='active'")
        self.db.execute("UPDATE staff_member SET employment_state='suspended' WHERE staff_member_id='active'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "requires active membership"):
            self.db.execute("UPDATE staff_login SET disabled_at_utc=NULL WHERE staff_member_id='active'")


if __name__ == "__main__":
    unittest.main()
