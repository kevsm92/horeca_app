import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from role_grant_policy import grant_role, is_grant_active


class RoleGrantPolicyTests(unittest.TestCase):
    def setUp(self):
        self.membership = {"venue_id": "venue-a", "staff_id": "staff-1", "status": "active", "revision": 2}
        self.manager = SimpleNamespace(authenticated=True, venue_id="venue-a", role="manager",
            capabilities=frozenset({"staff.roles.grant"}), actor_id="manager-1")
        self.now = datetime(2026, 12, 22, 20, tzinfo=timezone.utc)

    def grant(self, **kw):
        args = dict(membership=self.membership, principal=self.manager, role_code="shift_lead",
            grant_id="grant-1", expected_revision=2, permission_set_version="v1",
            granted_at=self.now, expires_at=self.now + timedelta(days=7))
        args.update(kw)
        return grant_role(**args)

    def test_creates_scoped_revisioned_auditable_grant(self):
        grant = self.grant()
        self.assertEqual((grant["venue_id"], grant["staff_id"], grant["revision"]), ("venue-a", "staff-1", 3))
        self.assertEqual(grant["granted_by"], "manager-1")
        self.assertIsNone(grant["revoked_at"])

    def test_denies_unauthenticated_cross_venue_and_missing_capability(self):
        principals = (
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
            SimpleNamespace(**{**vars(self.manager), "venue_id": "venue-b"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": frozenset()}),
        )
        for principal in principals:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                self.grant(principal=principal)

    def test_denies_self_grant_inactive_membership_and_unknown_role(self):
        self_grant = SimpleNamespace(**{**vars(self.manager), "actor_id": "staff-1"})
        with self.assertRaises(PermissionError):
            self.grant(principal=self_grant)
        with self.assertRaises(ValueError):
            self.grant(membership={**self.membership, "status": "inactive"})
        with self.assertRaises(ValueError):
            self.grant(role_code="owner")

    def test_rejects_stale_revision_and_bad_expiry(self):
        with self.assertRaises(RuntimeError):
            self.grant(expected_revision=1)
        with self.assertRaises(ValueError):
            self.grant(expires_at=self.now)

    def test_expiry_revocation_membership_and_version_fail_closed(self):
        grant = self.grant()
        args = dict(grant=grant, membership=self.membership, now=self.now,
                    enabled_permission_set_versions={"v1"})
        self.assertTrue(is_grant_active(**args))
        self.assertFalse(is_grant_active(**{**args, "now": self.now + timedelta(days=7)}))
        self.assertFalse(is_grant_active(**{**args, "grant": {**grant, "revoked_at": self.now.isoformat()}}))
        self.assertFalse(is_grant_active(**{**args, "membership": {**self.membership, "status": "inactive"}}))
        self.assertFalse(is_grant_active(**{**args, "enabled_permission_set_versions": {"v2"}}))

    def test_rejects_naive_clock(self):
        with self.assertRaises(ValueError):
            is_grant_active(grant=self.grant(), membership=self.membership,
                now=datetime(2026, 12, 22), enabled_permission_set_versions={"v1"})


if __name__ == "__main__":
    unittest.main()
