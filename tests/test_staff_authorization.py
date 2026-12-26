"""Focused tests for the pure staff capability evaluator."""
import unittest
from datetime import datetime, timedelta, timezone

from horeca_ops.staff_authorization import (
    CapabilityGrant, Principal, StaffIdentity, evaluate_capability,
)


class CapabilityPolicyTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 25, 20, tzinfo=timezone.utc)
        self.principal = Principal("synthetic-staff-1", True)
        self.staff = StaffIdentity(
            "synthetic-staff-1", True, "synthetic-business-1",
            frozenset({"synthetic-venue-1"}),
        )
        self.grant = CapabilityGrant(
            "grant-1", "synthetic-staff-1", "synthetic-business-1",
            "synthetic-venue-1", "roster.read",
            self.now - timedelta(hours=1), issuer_id="synthetic-manager-1",
        )

    def evaluate(self, **overrides):
        args = dict(
            principal=self.principal, staff=self.staff,
            resolved_venue_id="synthetic-venue-1", capability="roster.read",
            grants=[self.grant], now=self.now,
        )
        args.update(overrides)
        return evaluate_capability(**args)

    def test_exact_active_grant_allows(self):
        self.assertEqual(self.evaluate(), (True, "exact_active_grant"))

    def test_unauthenticated_denied(self):
        self.assertFalse(self.evaluate(principal=Principal("synthetic-staff-1", False))[0])

    def test_revoked_session_denied(self):
        self.assertFalse(self.evaluate(principal=Principal(
            "synthetic-staff-1", True, session_revoked=True
        ))[0])

    def test_expired_session_denied_at_boundary(self):
        self.assertFalse(self.evaluate(principal=Principal(
            "synthetic-staff-1", True, session_expires_at=self.now
        ))[0])

    def test_other_venue_denied(self):
        self.assertFalse(self.evaluate(resolved_venue_id="synthetic-venue-2")[0])

    def test_inactive_staff_denied(self):
        inactive = StaffIdentity(
            "synthetic-staff-1", False, "synthetic-business-1",
            frozenset({"synthetic-venue-1"}),
        )
        self.assertFalse(self.evaluate(staff=inactive)[0])

    def test_sibling_or_wildcard_capability_denied(self):
        self.assertFalse(self.evaluate(capability="roster.write")[0])
        self.assertFalse(self.evaluate(capability="*")[0])

    def test_missing_grant_store_denied(self):
        self.assertEqual(self.evaluate(grants=None)[1], "grant_store_unavailable")

    def test_grant_expiry_is_exclusive(self):
        expired = CapabilityGrant(
            "grant-expired", "synthetic-staff-1", "synthetic-business-1",
            "synthetic-venue-1", "roster.read",
            self.now - timedelta(days=1), effective_until=self.now,
            issuer_id="synthetic-manager-1",
        )
        self.assertFalse(self.evaluate(grants=[expired])[0])

    def test_revocation_is_effective_at_boundary(self):
        revoked = CapabilityGrant(
            "grant-revoked", "synthetic-staff-1", "synthetic-business-1",
            "synthetic-venue-1", "roster.read",
            self.now - timedelta(days=1), revoked_at=self.now,
            issuer_id="synthetic-manager-1",
        )
        self.assertFalse(self.evaluate(grants=[revoked])[0])

    def test_timezone_naive_evaluation_denied(self):
        self.assertEqual(
            self.evaluate(now=datetime(2026, 12, 25, 20))[1],
            "invalid_evaluation_time",
        )

    def test_missing_issuer_provenance_denied(self):
        untrusted = CapabilityGrant(
            "grant-no-issuer", "synthetic-staff-1", "synthetic-business-1",
            "synthetic-venue-1", "roster.read",
            self.now - timedelta(days=1),
        )
        self.assertFalse(self.evaluate(grants=[untrusted])[0])


if __name__ == "__main__":
    unittest.main()
