import sqlite3
import unittest
from pathlib import Path


ROOT = Path(__file__).parent
IDENTITY = ROOT / "migrations" / "2026-12-10_staff_identity.sql"
INVITATIONS = ROOT / "migrations" / "2026-12-10_staff_invitations.sql"


class StaffInvitationPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(IDENTITY.read_text(encoding="utf-8"))
        self.db.executescript(INVITATIONS.read_text(encoding="utf-8"))
        self.db.execute(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            ("staff-a", "venue-a", "Fictional Staff A", "onboarding",
             "2026-12-10T12:00:00Z", "2026-12-10T12:00:00Z"),
        )

    def tearDown(self):
        self.db.close()

    def insert_invitation(self, invitation_id="invite-a", digest="a" * 64):
        self.db.execute(
            """INSERT INTO staff_invitation
               (invitation_id, staff_member_id, venue_id, token_digest,
                issued_by_actor_id, issued_at_utc, expires_at_utc)
               VALUES (?,?,?,?,?,?,?)""",
            (invitation_id, "staff-a", "venue-a", digest, "manager-a",
             "2026-12-10T12:00:00Z", "2026-12-11T12:00:00Z"),
        )

    def test_digest_only_storage_and_one_pending_per_membership(self):
        self.insert_invitation()
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(staff_invitation)")}
        self.assertIn("token_digest", columns)
        self.assertNotIn("token", columns)
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_invitation("invite-b", "b" * 64)

    def test_digest_unique_and_membership_venue_scoped(self):
        self.insert_invitation()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO staff_invitation
                   (invitation_id, staff_member_id, venue_id, token_digest,
                    issued_by_actor_id, issued_at_utc, expires_at_utc)
                   VALUES (?,?,?,?,?,?,?)""",
                ("invite-x", "staff-a", "venue-b", "c" * 64, "manager-b",
                 "2026-12-10T12:00:00Z", "2026-12-11T12:00:00Z"),
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_invitation("invite-duplicate-digest", "a" * 64)

    def test_consumption_is_revisioned_and_terminal(self):
        self.insert_invitation()
        self.db.execute(
            """UPDATE staff_invitation
               SET status='consumed', consumed_at_utc=?, revision=revision+1
               WHERE invitation_id=? AND status='pending' AND revision=1""",
            ("2026-12-10T13:00:00Z", "invite-a"),
        )
        self.assertEqual(self.db.execute(
            "SELECT status, revision FROM staff_invitation WHERE invitation_id='invite-a'"
        ).fetchone(), ("consumed", 2))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE staff_invitation SET status='pending',
                   consumed_at_utc=NULL, revision=revision+1
                   WHERE invitation_id='invite-a'"""
            )

    def test_invitation_audit_is_append_only(self):
        self.insert_invitation()
        self.db.execute(
            "INSERT INTO staff_invitation_audit VALUES (?,?,?,?,?,?,?)",
            ("event-a", "invite-a", "venue-a", "manager-a", "issued",
             "2026-12-10T12:00:00Z", "request-a"),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE staff_invitation_audit SET action='revoked' WHERE event_id='event-a'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM staff_invitation_audit WHERE event_id='event-a'")


if __name__ == "__main__":
    unittest.main()
