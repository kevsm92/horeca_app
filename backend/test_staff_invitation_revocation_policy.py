import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from staff_invitation_revocation_policy import authorize_invitation_revocation


class StaffInvitationRevocationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.invitation = {
            "invitation_id": "invite-fictional-1",
            "venue_id": "venue-fictional-a",
            "status": "pending",
            "revision": 2,
        }
        self.now = datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)
        self.manager = SimpleNamespace(
            authenticated=True,
            venue_id="venue-fictional-a",
            role="manager",
            capabilities=frozenset({"staff.invitation.revoke"}),
            actor_id="manager-fictional-1",
        )

    def revoke(self, **overrides):
        args = dict(invitation=self.invitation, principal=self.manager,
                    expected_revision=2, event_id="event-fictional-1",
                    occurred_at=self.now)
        args.update(overrides)
        return authorize_invitation_revocation(**args)

    def test_returns_atomic_revision_guard_and_append_only_event_envelope(self):
        result = self.revoke()
        self.assertEqual(result["expected_status"], "pending")
        self.assertEqual(result["expected_revision"], 2)
        self.assertEqual((result["new_status"], result["new_revision"]), ("revoked", 3))
        self.assertEqual(result["revoked_by_actor_id"], "manager-fictional-1")
        self.assertEqual(result["audit_event"]["action"], "revoked")
        self.assertEqual(result["audit_event"]["occurred_at_utc"], "2026-12-11T09:00:00+00:00")
        self.assertTrue(result["raw_token_must_not_be_returned_or_logged"])
        self.assertFalse(result["delivery_required"])

    def test_denies_unauthenticated_wrong_venue_role_and_capability(self):
        cases = [
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
            SimpleNamespace(**{**vars(self.manager), "venue_id": "venue-fictional-b"}),
            SimpleNamespace(**{**vars(self.manager), "role": "staff"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": frozenset()}),
        ]
        for principal in cases:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                self.revoke(principal=principal)

    def test_only_pending_invitations_are_revocable(self):
        for status in ("consumed", "revoked", "expired"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                self.revoke(invitation={**self.invitation, "status": status})

    def test_stale_or_boolean_revision_conflicts(self):
        with self.assertRaisesRegex(RuntimeError, "conflict"):
            self.revoke(expected_revision=1)
        with self.assertRaises(ValueError):
            self.revoke(expected_revision=True)

    def test_missing_actor_event_id_or_naive_timestamp_fails_closed(self):
        principal = SimpleNamespace(**{**vars(self.manager), "actor_id": None})
        with self.assertRaises(PermissionError):
            self.revoke(principal=principal)
        with self.assertRaises(ValueError):
            self.revoke(event_id=" ")
        with self.assertRaises(ValueError):
            self.revoke(occurred_at=datetime(2026, 12, 11, 9, 0))


if __name__ == "__main__":
    unittest.main()
