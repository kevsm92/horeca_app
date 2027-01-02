import sqlite3
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from staff_invitation_revocation_store import revoke_invitation

ROOT = Path(__file__).parent
IDENTITY = ROOT / "migrations" / "2026-12-10_staff_identity.sql"
INVITATIONS = ROOT / "migrations" / "2026-12-10_staff_invitations.sql"
NOW = datetime(2026, 12, 28, 8, tzinfo=timezone.utc)


class InvitationRevocationStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(IDENTITY.read_text(encoding="utf-8"))
        self.db.executescript(INVITATIONS.read_text(encoding="utf-8"))
        self.db.execute("INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
                        ("staff-a", "venue-a", "Fictional A", "onboarding",
                         "2026-12-28T07:00:00Z", "2026-12-28T07:00:00Z"))
        self.db.execute("""INSERT INTO staff_invitation
            (invitation_id, staff_member_id, venue_id, token_digest,
             issued_by_actor_id, issued_at_utc, expires_at_utc)
            VALUES (?,?,?,?,?,?,?)""",
            ("invite-a", "staff-a", "venue-a", "a"*64, "manager-issuer",
             "2026-12-28T07:00:00Z", "2026-12-29T07:00:00Z"))
        self.db.commit()
        self.manager = SimpleNamespace(authenticated=True, venue_id="venue-a",
            actor_id="manager-reviewer", role="manager",
            capabilities={"staff.invitation.revoke"})

    def tearDown(self):
        self.db.close()

    def revoke(self, **overrides):
        args = dict(principal=self.manager, invitation_id="invite-a",
            expected_revision=1, event_id="revoke-event-1", request_id="request-1",
            occurred_at=NOW)
        args.update(overrides)
        return revoke_invitation(self.db, **args)

    def state(self):
        return self.db.execute("SELECT status, revision, revoked_at_utc FROM staff_invitation").fetchone()

    def test_revocation_and_audit_commit_together(self):
        result = self.revoke()
        self.assertEqual(self.state(), ("revoked", 2, NOW.isoformat()))
        self.assertEqual(self.db.execute(
            "SELECT actor_id, action, request_id FROM staff_invitation_audit").fetchone(),
            ("manager-reviewer", "revoked", "request-1"))
        self.assertFalse(result["delivery_performed"])
        self.assertFalse(result["raw_token_returned"])

    def test_auth_role_capability_and_venue_are_required(self):
        invalid = [
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
            SimpleNamespace(**{**vars(self.manager), "role": "staff"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": set()}),
        ]
        for principal in invalid:
            with self.assertRaises(PermissionError):
                self.revoke(principal=principal)
        with self.assertRaises(LookupError):
            self.revoke(principal=SimpleNamespace(**{**vars(self.manager), "venue_id": "venue-b"}))
        self.assertEqual(self.state()[0], "pending")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM staff_invitation_audit").fetchone()[0], 0)

    def test_missing_invitation_is_not_disclosed_across_venues(self):
        with self.assertRaises(LookupError):
            self.revoke(principal=SimpleNamespace(**{**vars(self.manager), "venue_id": "venue-b"}))
        self.assertEqual(self.state()[0], "pending")

    def test_stale_revision_and_terminal_state_fail_without_audit(self):
        with self.assertRaises(RuntimeError):
            self.revoke(expected_revision=2)
        self.revoke()
        with self.assertRaises(ValueError):
            self.revoke(event_id="revoke-event-2")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM staff_invitation_audit").fetchone()[0], 1)

    def test_duplicate_audit_event_rolls_back_status_change(self):
        self.db.execute("INSERT INTO staff_invitation_audit VALUES (?,?,?,?,?,?,?)",
            ("revoke-event-1", "invite-a", "venue-a", "manager-reviewer", "issued",
             "2026-12-28T07:30:00Z", "prior-request"))
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.revoke()
        self.assertEqual(self.state()[0:2], ("pending", 1))

    def test_audit_ledger_remains_append_only(self):
        self.revoke()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE staff_invitation_audit SET action='issued'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM staff_invitation_audit")

    def test_missing_request_id_and_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            self.revoke(request_id=" ")
        with self.assertRaises(ValueError):
            self.revoke(occurred_at=datetime(2026, 12, 28, 8))
        self.assertEqual(self.state()[0], "pending")


if __name__ == "__main__":
    unittest.main()
