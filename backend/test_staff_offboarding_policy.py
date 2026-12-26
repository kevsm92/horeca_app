import unittest
from types import SimpleNamespace

from staff_offboarding_policy import authorize_staff_offboarding


class StaffOffboardingPolicyTests(unittest.TestCase):
    def setUp(self):
        self.membership = {
            "membership_id": "membership-fictional-1",
            "venue_id": "venue-fictional-a",
            "staff_identity_id": "staff-fictional-1",
            "status": "active",
        }
        self.manager = SimpleNamespace(
            authenticated=True,
            venue_id="venue-fictional-a",
            role="manager",
            capabilities=frozenset({"staff.membership.offboard"}),
            actor_id="manager-fictional-1",
        )

    def test_returns_server_resolved_scope_and_expected_status(self):
        self.assertEqual(
            authorize_staff_offboarding(membership=self.membership, principal=self.manager),
            {
                "membership_id": "membership-fictional-1",
                "venue_id": "venue-fictional-a",
                "staff_identity_id": "staff-fictional-1",
                "offboarded_by_actor_id": "manager-fictional-1",
                "expected_status": "active",
            },
        )

    def test_denies_unauthenticated_wrong_venue_role_or_capability(self):
        cases = [
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
            SimpleNamespace(**{**vars(self.manager), "venue_id": "venue-fictional-b"}),
            SimpleNamespace(**{**vars(self.manager), "role": "staff"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": frozenset()}),
        ]
        for principal in cases:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                authorize_staff_offboarding(membership=self.membership, principal=principal)

    def test_allows_only_pending_or_active_memberships(self):
        for status in ("inactive", "offboarded", "deleted", None):
            with self.subTest(status=status), self.assertRaises(ValueError):
                authorize_staff_offboarding(
                    membership={**self.membership, "status": status}, principal=self.manager
                )

    def test_rejects_self_offboarding_and_missing_identity(self):
        principal = SimpleNamespace(**{**vars(self.manager), "actor_id": "staff-fictional-1"})
        with self.assertRaises(PermissionError):
            authorize_staff_offboarding(membership=self.membership, principal=principal)
        with self.assertRaises(ValueError):
            authorize_staff_offboarding(
                membership={**self.membership, "staff_identity_id": ""}, principal=self.manager
            )

    def test_missing_actor_or_membership_scope_fails_closed(self):
        principal = SimpleNamespace(**{**vars(self.manager), "actor_id": None})
        with self.assertRaises(PermissionError):
            authorize_staff_offboarding(membership=self.membership, principal=principal)
        with self.assertRaises(ValueError):
            authorize_staff_offboarding(
                membership={**self.membership, "membership_id": ""}, principal=self.manager
            )


if __name__ == "__main__":
    unittest.main()
