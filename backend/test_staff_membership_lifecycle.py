import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from staff_membership_lifecycle import transition_membership


class MembershipLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.member = {"membership_id": "m-1", "venue_id": "venue-a",
                       "status": "pending", "revision": 1}
        self.now = datetime(2026, 12, 10, 5, tzinfo=timezone.utc)

    def principal(self, venue="venue-a", role="manager", caps=None):
        return SimpleNamespace(authenticated=True, venue_id=venue, role=role,
                               actor_id="manager-fictional",
                               capabilities=frozenset(caps or {"staff.membership.activate"}))

    def activate(self, **kwargs):
        args = dict(membership=self.member, principal=self.principal(),
                    target_state="active", expected_revision=1,
                    event_id="evt-1", occurred_at=self.now)
        args.update(kwargs)
        return transition_membership(**args)

    def test_pending_activation_is_attributed_and_revisioned(self):
        updated, event = self.activate()
        self.assertEqual((updated["status"], updated["revision"]), ("active", 2))
        self.assertEqual((event["from_state"], event["to_state"]), ("pending", "active"))
        self.assertEqual(event["actor_id"], "manager-fictional")
        self.assertTrue(event["occurred_at"].endswith("+00:00"))
        self.assertFalse(event["sessions_revocation_required"])

    def test_cross_venue_and_missing_capability_denied(self):
        with self.assertRaises(PermissionError):
            self.activate(principal=self.principal(venue="venue-b"))
        with self.assertRaises(PermissionError):
            self.activate(principal=self.principal(caps=set()))

    def test_unauthenticated_denied(self):
        p = self.principal()
        p.authenticated = False
        with self.assertRaises(PermissionError):
            self.activate(principal=p)

    def test_stale_revision_conflicts_without_mutating_input(self):
        with self.assertRaisesRegex(RuntimeError, "conflict"):
            self.activate(expected_revision=0)
        self.assertEqual(self.member["status"], "pending")

    def test_deactivation_requires_reason_and_capability(self):
        active = dict(self.member, status="active", revision=3)
        p = self.principal(caps={"staff.membership.deactivate"})
        with self.assertRaises(ValueError):
            transition_membership(membership=active, principal=p,
                target_state="inactive", expected_revision=3, event_id="e",
                occurred_at=self.now)
        updated, event = transition_membership(membership=active, principal=p,
            target_state="inactive", expected_revision=3, event_id="e",
            occurred_at=self.now, reason_category="left")
        self.assertEqual(updated["status"], "inactive")
        self.assertEqual(event["reason_category"], "left")
        self.assertTrue(event["sessions_revocation_required"])

    def test_reactivation_and_direct_inactive_creation_rejected(self):
        inactive = dict(self.member, status="inactive", revision=2)
        with self.assertRaises(ValueError):
            transition_membership(membership=inactive, principal=self.principal(),
                target_state="active", expected_revision=2, event_id="e",
                occurred_at=self.now)
        with self.assertRaises(ValueError):
            self.activate(target_state="inactive", reason_category="left",
                principal=self.principal(caps={"staff.membership.cancel"}))

    def test_invalid_timestamp_and_bool_revision_rejected(self):
        with self.assertRaises(ValueError):
            self.activate(occurred_at=datetime(2026, 12, 10))
        with self.assertRaises(ValueError):
            self.activate(expected_revision=True)


if __name__ == "__main__":
    unittest.main()
