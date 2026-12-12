import unittest
from types import SimpleNamespace

from staff_invitation_issue_policy import authorize_invitation_issue


class StaffInvitationIssuePolicyTests(unittest.TestCase):
    def setUp(self):
        self.membership = {
            "membership_id": "membership-fictional-1",
            "venue_id": "venue-fictional-a",
            "status": "pending",
        }
        self.manager = SimpleNamespace(
            authenticated=True,
            venue_id="venue-fictional-a",
            role="manager",
            capabilities=frozenset({"staff.invitation.issue"}),
            actor_id="manager-fictional-1",
        )

    def test_returns_only_server_resolved_scope_and_actor(self):
        self.assertEqual(
            authorize_invitation_issue(
                membership=self.membership, principal=self.manager
            ),
            {
                "membership_id": "membership-fictional-1",
                "venue_id": "venue-fictional-a",
                "issued_by_actor_id": "manager-fictional-1",
            },
        )

    def test_unauthenticated_wrong_venue_wrong_role_and_missing_capability_denied(self):
        cases = [
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
            SimpleNamespace(**{**vars(self.manager), "venue_id": "venue-fictional-b"}),
            SimpleNamespace(**{**vars(self.manager), "role": "staff"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": frozenset()}),
        ]
        for principal in cases:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                authorize_invitation_issue(
                    membership=self.membership, principal=principal
                )

    def test_only_pending_membership_can_be_invited(self):
        for state in ("active", "inactive", "offboarded"):
            with self.subTest(state=state), self.assertRaises(ValueError):
                authorize_invitation_issue(
                    membership={**self.membership, "status": state},
                    principal=self.manager,
                )

    def test_missing_membership_or_actor_identity_fails_closed(self):
        with self.assertRaises(ValueError):
            authorize_invitation_issue(
                membership={**self.membership, "membership_id": ""},
                principal=self.manager,
            )
        principal = SimpleNamespace(
            authenticated=True, venue_id="venue-fictional-a", role="manager",
            capabilities={"staff.invitation.issue"}, actor_id=None,
        )
        with self.assertRaises(PermissionError):
            authorize_invitation_issue(
                membership=self.membership, principal=principal
            )


if __name__ == "__main__":
    unittest.main()
