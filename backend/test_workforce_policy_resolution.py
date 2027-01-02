import unittest
from datetime import date

from workforce_policy_resolution import resolve_workforce_policy


class WorkforcePolicyResolutionTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "policy_id": "policy-kitchen-a",
            "version": 2,
            "business_id": "business-a",
            "venue_id": "venue-a",
            "worker_categories": ["employee"],
            "effective_from": "2027-01-01",
            "effective_until": "2027-12-31",
            "status": "approved",
            "source_ids": ["JC-302-CBA-2027", "WORK-REG-REV-4"],
            "reviewer_id": "reviewer-fictional",
            "approved_at_utc": "2026-12-20T10:00:00Z",
        }
        self.args = dict(business_id="business-a", venue_id="venue-a",
                         worker_category="employee", shift_date=date(2027, 1, 2))

    def test_resolves_exact_approved_profile_and_provenance(self):
        result = resolve_workforce_policy([self.profile], **self.args)
        self.assertEqual(result, {
            "status": "resolved", "reason": None,
            "policy_id": "policy-kitchen-a", "version": 2,
            "source_ids": ("JC-302-CBA-2027", "WORK-REG-REV-4"),
        })

    def test_unknown_profile_fails_closed(self):
        self.assertEqual(resolve_workforce_policy([], **self.args)["reason"],
                         "no_applicable_profile")

    def test_future_profile_is_not_applied_retroactively(self):
        self.profile["effective_from"] = "2027-02-01"
        self.assertEqual(resolve_workforce_policy([self.profile], **self.args)["status"],
                         "needs_qualified_review")

    def test_worker_categories_at_same_venue_resolve_separately(self):
        other = dict(self.profile, policy_id="student-policy", worker_categories=["student"])
        result = resolve_workforce_policy([self.profile, other], **self.args)
        self.assertEqual(result["policy_id"], "policy-kitchen-a")

    def test_overlapping_approved_profiles_are_ambiguous(self):
        other = dict(self.profile, policy_id="policy-overlap", version=1)
        result = resolve_workforce_policy([self.profile, other], **self.args)
        self.assertEqual(result["reason"], "overlapping_approved_profiles")
        self.assertIsNone(result["policy_id"])

    def test_unapproved_or_unproven_profile_requires_review(self):
        self.profile["status"] = "draft"
        result = resolve_workforce_policy([self.profile], **self.args)
        self.assertEqual(result["status"], "needs_qualified_review")
        self.assertEqual(result["policy_id"], "policy-kitchen-a")

    def test_missing_source_provenance_cannot_resolve(self):
        self.profile["source_ids"] = []
        self.assertEqual(resolve_workforce_policy([self.profile], **self.args)["status"],
                         "needs_qualified_review")

    def test_cross_venue_profile_is_not_visible_to_resolution(self):
        self.profile["venue_id"] = "venue-other"
        self.assertEqual(resolve_workforce_policy([self.profile], **self.args)["reason"],
                         "no_applicable_profile")

    def test_invalid_dates_and_non_date_shift_input_are_rejected(self):
        self.profile["effective_from"] = "01-01-2027"
        with self.assertRaises(ValueError):
            resolve_workforce_policy([self.profile], **self.args)
        with self.assertRaises(ValueError):
            resolve_workforce_policy([], **dict(self.args, shift_date="2027-01-02"))


if __name__ == "__main__":
    unittest.main()
