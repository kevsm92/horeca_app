import sqlite3
import unittest
from datetime import datetime, timezone
from pathlib import Path

from staff_offboarding_store import offboard_staff

MIGRATION = Path(__file__).with_name("migrations") / "2026-12-10_staff_identity.sql"


class StaffOffboardingStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(MIGRATION.read_text(encoding="utf-8"))
        self.db.execute(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            ("staff-a", "venue-a", "Fictional A", "active",
             "2026-12-16T08:00:00Z", "2026-12-16T08:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO staff_login VALUES (?,?,?,?,?,?,?,?)",
            ("login-a", "staff-a", "venue-a", "a@example.invalid",
             "$argon2id$" + "x" * 30, 1, None, "2026-12-16T08:00:00Z"),
        )
        self.db.execute(
            "INSERT INTO staff_role_grant VALUES (?,?,?,?,?,?,?,?)",
            ("grant-a", "staff-a", "venue-a", "staff", "manager-a",
             "2026-12-16T08:00:00Z", None, None),
        )
        self.db.commit()
        self.scope = {
            "membership_id": "membership-a", "venue_id": "venue-a",
            "staff_identity_id": "staff-a", "offboarded_by_actor_id": "manager-a",
            "expected_status": "active",
        }
        self.now = datetime(2026, 12, 16, 8, 30, tzinfo=timezone.utc)

    def tearDown(self):
        self.db.close()

    def run_offboard(self, **overrides):
        args = {
            "scope": self.scope, "request_id": "request-a",
            "event_id": "event-a", "occurred_at": self.now,
        }
        args.update(overrides)
        return offboard_staff(self.db, **args)

    def test_offboarding_atomically_disables_login_revokes_grants_and_audits(self):
        result = self.run_offboard()
        self.assertEqual(result["employment_state"], "offboarded")
        self.assertEqual(
            self.db.execute("SELECT employment_state FROM staff_member").fetchone()[0],
            "offboarded",
        )
        self.assertEqual(
            self.db.execute(
                "SELECT disabled_at_utc, credential_version FROM staff_login"
            ).fetchone(),
            (self.now.isoformat(), 2),
        )
        self.assertIsNotNone(
            self.db.execute("SELECT revoked_at_utc FROM staff_role_grant").fetchone()[0]
        )
        self.assertEqual(
            self.db.execute("SELECT action FROM staff_audit_event").fetchone()[0],
            "offboarded",
        )

    def test_wrong_venue_or_state_fails_without_partial_changes(self):
        with self.assertRaises(RuntimeError):
            self.run_offboard(scope={**self.scope, "venue_id": "venue-b"})
        with self.assertRaises(RuntimeError):
            self.run_offboard(scope={**self.scope, "expected_status": "pending"})
        self.assertEqual(
            self.db.execute("SELECT employment_state FROM staff_member").fetchone()[0],
            "active",
        )
        self.assertIsNone(
            self.db.execute("SELECT disabled_at_utc FROM staff_login").fetchone()[0]
        )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM staff_audit_event").fetchone()[0], 0
        )

    def test_duplicate_audit_event_rolls_back_all_mutations(self):
        self.db.execute(
            "INSERT INTO staff_audit_event VALUES (?,?,?,?,?,?,?,?)",
            ("event-a", "venue-a", "manager-a", "staff-a", "onboarded",
             "2026-12-16T08:00:00Z", "old-request", "{}"),
        )
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.run_offboard()
        self.assertEqual(
            self.db.execute("SELECT employment_state FROM staff_member").fetchone()[0],
            "active",
        )
        self.assertIsNone(
            self.db.execute("SELECT disabled_at_utc FROM staff_login").fetchone()[0]
        )
        self.assertIsNone(
            self.db.execute("SELECT revoked_at_utc FROM staff_role_grant").fetchone()[0]
        )

    def test_naive_timestamp_and_nested_transaction_are_rejected(self):
        with self.assertRaises(ValueError):
            self.run_offboard(occurred_at=datetime(2026, 12, 16))
        self.db.execute("BEGIN")
        with self.assertRaises(RuntimeError):
            self.run_offboard()
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
