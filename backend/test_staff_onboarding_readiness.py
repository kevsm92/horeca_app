import unittest
from datetime import datetime, timezone
from backend.staff_onboarding_readiness import (
    REQUIRED_STEPS, evaluate_onboarding_readiness,
)


class OnboardingReadinessTests(unittest.TestCase):
    def setUp(self):
        self.membership = {"venue_id": "venue-a", "status": "active"}
        self.steps = {
            key: {
                "status": "completed", "record_id": f"record-{key}",
                "actor_id": "manager-fictional",
                "occurred_at": datetime(2026, 12, 18, 1, tzinfo=timezone.utc),
            }
            for key in REQUIRED_STEPS
        }
        self.steps["safety_sop_acknowledgement"]["sop_revision_id"] = "sop-rev-3"

    def evaluate(self, **kwargs):
        args = dict(membership=self.membership, steps=self.steps, venue_id="venue-a")
        args.update(kwargs)
        return evaluate_onboarding_readiness(**args)

    def test_complete_evidence_is_ready_but_does_not_activate_or_certify(self):
        result = self.evaluate()
        self.assertTrue(result["ready"])
        self.assertEqual(result["missing_steps"], [])
        self.assertFalse(result["activation_performed"])
        self.assertFalse(result["legal_compliance_certified"])

    def test_missing_step_is_not_inferred_complete(self):
        del self.steps["station_training_signoff"]
        result = self.evaluate()
        self.assertFalse(result["ready"])
        self.assertEqual(result["missing_steps"], ["station_training_signoff"])

    def test_sop_acknowledgement_must_name_exact_revision(self):
        del self.steps["safety_sop_acknowledgement"]["sop_revision_id"]
        self.assertIn("safety_sop_acknowledgement", self.evaluate()["missing_steps"])

    def test_missing_actor_record_or_timezone_fails_closed(self):
        self.steps["venue_induction"]["actor_id"] = ""
        self.steps["role_grant_review"]["occurred_at"] = datetime(2026, 12, 18)
        result = self.evaluate()
        self.assertIn("venue_induction", result["missing_steps"])
        self.assertIn("role_grant_review", result["missing_steps"])

    def test_inactive_membership_never_passes(self):
        self.membership["status"] = "pending"
        result = self.evaluate()
        self.assertFalse(result["ready"])
        self.assertEqual(result["reason"], "membership_not_active")

    def test_cross_venue_and_unknown_steps_rejected(self):
        with self.assertRaises(PermissionError):
            self.evaluate(venue_id="venue-b")
        with self.assertRaises(ValueError):
            self.evaluate(steps=dict(self.steps, manager_override={"status": "completed"}))


if __name__ == "__main__":
    unittest.main()
