import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from staff_role_grants import create_staff_role_grant


class StaffRoleGrantTests(unittest.TestCase):
    def setUp(self):
        self.membership = {
            "membership_id": "membership-1", "venue_id": "venue-a",
            "staff_identity_id": "staff-1", "status": "active",
        }
        self.principal = SimpleNamespace(
            authenticated=True, venue_id="venue-a", role="manager",
            actor_id="manager-1", capabilities=frozenset({"staff.roles.assign"}),
            assignable_roles=frozenset({"server", "bartender", "chef", "shift_lead"}),
        )
        self.now = datetime(2026, 12, 16, 7, tzinfo=timezone.utc)

    def call_policy(self, **overrides):
        args = dict(
            membership=self.membership, principal=self.principal,
            role_code="server", grant_id="grant-1", event_id="event-1",
            expected_revision=2, current_revision=2, occurred_at=self.now,
            existing_grants=(),
        )
        args.update(overrides)
        return create_staff_role_grant(**args)

    def test_creates_scoped_revisioned_grant_and_audit_event(self):
        grant, event = self.call_policy()
        self.assertEqual(grant["venue_id"], "venue-a")
        self.assertEqual(grant["staff_identity_id"], "staff-1")
        self.assertEqual(grant["status"], "active")
        self.assertEqual(grant["revision"], 3)
        self.assertEqual(event["action"], "granted")
        self.assertEqual(event["actor_id"], "manager-1")
        self.assertTrue(event["occurred_at"].endswith("+00:00"))

    def test_rejects_unauthenticated_wrong_venue_and_missing_capability(self):
        for changes in (
            {"authenticated": False},
            {"venue_id": "venue-b"},
            {"capabilities": frozenset()},
            {"role": "staff"},
        ):
            principal = SimpleNamespace(**{**vars(self.principal), **changes})
            with self.subTest(changes=changes), self.assertRaises(PermissionError):
                self.call_policy(principal=principal)

    def test_prevents_self_assignment_and_privileged_role_escalation(self):
        self.call_policy(role_code="owner") if False else None
        self.principal.actor_id = "staff-1"
        with self.assertRaises(PermissionError):
            self.call_policy()
        self.principal.actor_id = "manager-1"
        self.principal.assignable_roles = frozenset({"owner", "manager", "hr_manager"})
        for role in ("owner", "manager", "hr_manager"):
            with self.subTest(role=role), self.assertRaises(PermissionError):
                self.call_policy(role_code=role)

    def test_only_active_memberships_can_receive_roles(self):
        for status in ("pending", "inactive", "offboarded"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                self.call_policy(membership={**self.membership, "status": status})

    def test_stale_revision_and_duplicate_active_grant_are_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "conflict"):
            self.call_policy(expected_revision=1)
        duplicate = {"venue_id": "venue-a", "staff_identity_id": "staff-1",
                     "role_code": "server", "status": "active"}
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.call_policy(existing_grants=(duplicate,))

    def test_requires_trusted_timezone_and_valid_identifiers(self):
        with self.assertRaises(ValueError):
            self.call_policy(occurred_at=datetime(2026, 12, 16))
        with self.assertRaises(ValueError):
            self.call_policy(grant_id="")
        with self.assertRaises(ValueError):
            self.call_policy(current_revision=True, expected_revision=True)


if __name__ == "__main__":
    unittest.main()
