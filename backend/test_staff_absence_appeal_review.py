import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from backend.staff_absence_appeal_review import review_absence_appeal


class AbsenceAppealReviewTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="v1",
            actor_id="manager-2", can_review_absence_appeals=True)
        self.appeal = {"appeal_id":"ap1","venue_id":"v1","request_id":"r1",
            "staff_id":"staff-1","status":"pending_review","revision":1}
        self.request = {"request_id":"r1","venue_id":"v1","staff_id":"staff-1",
            "decision_actor_id":"manager-1","status":"rejected"}
        self.args = dict(principal=self.principal, appeal=self.appeal,
            request=self.request, review_id="rv1", event_id="ev1",
            expected_appeal_revision=1, decision_code="uphold_rejection",
            occurred_at=datetime(2026,12,26,4,tzinfo=timezone.utc))

    def test_records_separate_review_and_event_without_mutating_source(self):
        original_appeal, original_request = dict(self.appeal), dict(self.request)
        review, event = review_absence_appeal(**self.args)
        self.assertEqual(self.appeal, original_appeal)
        self.assertEqual(self.request, original_request)
        self.assertEqual(review["status"], "rejected")
        self.assertEqual(review["reviewer_id"], "manager-2")
        self.assertEqual(event["action"], "appeal_reviewed")

    def test_requires_authorized_authenticated_independent_manager(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="v1", actor_id="manager-2", can_review_absence_appeals=True),
            SimpleNamespace(authenticated=True, venue_id="v1", actor_id="manager-2", can_review_absence_appeals=False),
            SimpleNamespace(authenticated=True, venue_id="v1", actor_id="manager-1", can_review_absence_appeals=True),
            SimpleNamespace(authenticated=True, venue_id="v1", actor_id="staff-1", can_review_absence_appeals=True),
            SimpleNamespace(authenticated=True, venue_id="v2", actor_id="manager-2", can_review_absence_appeals=True),
        ):
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                review_absence_appeal(**dict(self.args, principal=principal))

    def test_rejects_mismatched_or_non_pending_records(self):
        with self.assertRaisesRegex(ValueError, "mismatch"):
            review_absence_appeal(**dict(self.args, request=dict(self.request, request_id="other")))
        with self.assertRaisesRegex(ValueError, "only pending"):
            review_absence_appeal(**dict(self.args, appeal=dict(self.appeal, status="approved")))

    def test_revision_and_decision_are_guarded(self):
        with self.assertRaisesRegex(ValueError, "revision conflict"):
            review_absence_appeal(**dict(self.args, expected_appeal_revision=2))
        with self.assertRaisesRegex(ValueError, "unsupported"):
            review_absence_appeal(**dict(self.args, decision_code="approve_payroll"))

    def test_reassessment_is_not_an_approval_or_payroll_command(self):
        review, _ = review_absence_appeal(**dict(self.args, decision_code="reopen_for_reassessment"))
        self.assertEqual(review["status"], "reassessment_required")
        self.assertNotIn("payroll", str(review).lower())
        self.assertNotIn("wage", str(review).lower())

    def test_timestamp_and_identifiers_are_required(self):
        for changes in ({"occurred_at":datetime(2026,12,26,4)},
                        {"review_id":" "}, {"event_id":" "}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                review_absence_appeal(**dict(self.args, **changes))


if __name__ == "__main__":
    unittest.main()
