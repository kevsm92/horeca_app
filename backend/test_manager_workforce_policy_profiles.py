import sqlite3
import tempfile
import unittest
from datetime import datetime, date, timezone
from pathlib import Path
from unittest.mock import Mock

from manager_workforce_policy_profiles import (
    ManagerWorkforcePolicyProfiles, TrustedWorkforceActor,
)
from workforce_policy_profile_store import PolicyProfileConflict, WorkforcePolicyProfileStore


ROOT = Path(__file__).parent


class ManagerWorkforcePolicyProfilesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        db = Path(self.temp.name) / "policy.sqlite"
        with sqlite3.connect(db) as conn:
            conn.executescript((ROOT / "migrations" / "2027-01-02_workforce_policy_profiles.sql").read_text())
        self.store = WorkforcePolicyProfileStore(db)
        self.now = datetime(2027, 1, 2, 8, 30, tzinfo=timezone.utc)
        self.service = ManagerWorkforcePolicyProfiles(self.store, clock=lambda: self.now)
        self.manager = TrustedWorkforceActor(
            "manager-a", "business-a", "venue-a", True, True,
            frozenset({"workforce_policy.manage", "workforce_policy.approve", "workforce_policy.read"}),
        )

    def tearDown(self):
        self.temp.cleanup()

    def create(self, **overrides):
        values = dict(actor=self.manager, policy_id="horeca-worktime", version=1,
            worker_categories=["employee"], effective_from="2027-01-01",
            effective_until="2027-12-31", source_ids=["JC-302-CBA-2027"])
        values.update(overrides)
        return self.service.create_draft(**values)

    def test_create_and_list_derive_exact_tenant_from_trusted_actor(self):
        self.create()
        profiles = self.service.list_versions(actor=self.manager, policy_id="horeca-worktime")
        self.assertEqual(len(profiles), 1)
        self.assertEqual((profiles[0]["business_id"], profiles[0]["venue_id"]),
                         ("business-a", "venue-a"))
        other = TrustedWorkforceActor("manager-b", "business-b", "venue-b", True, True,
                                      frozenset({"workforce_policy.manage"}))
        self.assertEqual(self.service.list_versions(actor=other, policy_id="horeca-worktime"), ())

    def test_authentication_membership_and_exact_capability_fail_before_store(self):
        spy = Mock()
        service = ManagerWorkforcePolicyProfiles(spy, clock=lambda: self.now)
        denied = [
            TrustedWorkforceActor("m", "b", "v", False, True, frozenset({"workforce_policy.manage"})),
            TrustedWorkforceActor("m", "b", "v", True, False, frozenset({"workforce_policy.manage"})),
            TrustedWorkforceActor("m", "b", "v", True, True, frozenset({"manager"})),
        ]
        for actor in denied:
            with self.assertRaises(PermissionError):
                service.create_draft(actor=actor, policy_id="p", version=1,
                    worker_categories=["employee"], effective_from="2027-01-01",
                    effective_until=None, source_ids=["source-1"])
        spy.create_draft.assert_not_called()

    def test_approval_requires_separate_capability(self):
        self.create()
        manage_only = TrustedWorkforceActor("m", "business-a", "venue-a", True, True,
                                            frozenset({"workforce_policy.manage"}))
        with self.assertRaises(PermissionError):
            self.service.approve_draft(actor=manage_only, policy_id="horeca-worktime",
                version=1, expected_status="draft", expected_version=1, idempotency_key="req-1")

    def test_approval_uses_server_actor_and_clock_and_replay_is_idempotent(self):
        self.create()
        approved = self.service.approve_draft(actor=self.manager, policy_id="horeca-worktime",
            version=1, expected_status="draft", expected_version=1, idempotency_key="req-1")
        replay = self.service.approve_draft(actor=self.manager, policy_id="horeca-worktime",
            version=1, expected_status="draft", expected_version=1, idempotency_key="req-1")
        self.assertEqual(approved, replay)
        self.assertEqual(approved["reviewer_id"], "manager-a")
        self.assertEqual(approved["approved_at_utc"], "2027-01-02T08:30:00+00:00")
        with self.store.connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM workforce_policy_approval_event").fetchone()[0], 1)

    def test_new_idempotency_key_cannot_reapprove_and_stale_state_conflicts(self):
        self.create()
        self.service.approve_draft(actor=self.manager, policy_id="horeca-worktime",
            version=1, expected_status="draft", expected_version=1, idempotency_key="req-1")
        with self.assertRaises(PolicyProfileConflict):
            self.service.approve_draft(actor=self.manager, policy_id="horeca-worktime",
                version=1, expected_status="draft", expected_version=1, idempotency_key="req-2")
        with self.assertRaises(PolicyProfileConflict):
            self.service.approve_draft(actor=self.manager, policy_id="horeca-worktime",
                version=1, expected_status="approved", expected_version=1, idempotency_key="req-1")

    def test_reused_idempotency_key_with_different_policy_payload_conflicts(self):
        self.create()
        self.service.approve_draft(actor=self.manager, policy_id="horeca-worktime",
            version=1, expected_status="draft", expected_version=1, idempotency_key="same-key")
        self.service.create_draft(actor=self.manager, policy_id="another-policy", version=1,
            worker_categories=["employee"], effective_from="2027-01-01",
            effective_until="2027-12-31", source_ids=["JC-302-CBA-2027"])
        with self.assertRaises(PolicyProfileConflict):
            self.service.approve_draft(actor=self.manager, policy_id="another-policy",
                version=1, expected_status="draft", expected_version=1, idempotency_key="same-key")

    def test_resolver_preserves_needs_review_for_missing_profile(self):
        result = self.service.resolve_for_shift(actor=self.manager, policy_id="missing",
            worker_category="employee", shift_date=date(2027, 1, 2))
        self.assertEqual(result["status"], "needs_qualified_review")
        self.assertEqual(result["reason"], "no_applicable_profile")


    def test_resolver_requires_explicit_read_capability_before_store_access(self):
        spy = Mock()
        service = ManagerWorkforcePolicyProfiles(spy, clock=lambda: self.now)
        manager_without_read = TrustedWorkforceActor(
            "manager-a", "business-a", "venue-a", True, True,
            frozenset({"workforce_policy.manage", "workforce_policy.approve"}),
        )
        with self.assertRaises(PermissionError):
            service.resolve_for_shift(
                actor=manager_without_read, policy_id="horeca-worktime",
                worker_category="employee", shift_date=date(2027, 1, 2),
            )
        spy.list_versions.assert_not_called()

    def test_resolver_isolates_profiles_by_trusted_venue(self):
        self.create()
        self.service.approve_draft(
            actor=self.manager, policy_id="horeca-worktime", version=1,
            expected_status="draft", expected_version=1, idempotency_key="resolve-venue-a",
        )
        other_venue = TrustedWorkforceActor(
            "manager-b", "business-a", "venue-b", True, True,
            frozenset({"workforce_policy.read"}),
        )
        result = self.service.resolve_for_shift(
            actor=other_venue, policy_id="horeca-worktime",
            worker_category="employee", shift_date=date(2027, 1, 2),
        )
        self.assertEqual(result["status"], "needs_qualified_review")
        self.assertEqual(result["reason"], "no_applicable_profile")
        self.assertIsNone(result["policy_id"])


if __name__ == "__main__":
    unittest.main()
