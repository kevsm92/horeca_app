from datetime import datetime, timedelta, timezone
import unittest

from horeca_ops.availability import (
    AvailabilityRequest,
    AvailabilityStatus,
    review_availability_request,
)

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)


def request(**overrides):
    values = dict(
        request_id="ar-1",
        venue_id="v1",
        staff_id="s1",
        starts_at=NOW + timedelta(days=1),
        ends_at=NOW + timedelta(days=2),
        created_at=NOW,
    )
    values.update(overrides)
    return AvailabilityRequest(**values)


class AvailabilityReviewTests(unittest.TestCase):
    def review(self, item=None, **overrides):
        values = dict(
            server_venue_id="v1",
            reviewer_id="m1",
            reviewer_venue_id="v1",
            reviewer_active=True,
            has_review_capability=True,
            decision=AvailabilityStatus.APPROVED,
            reviewed_at=NOW + timedelta(minutes=1),
        )
        values.update(overrides)
        return review_availability_request(item or request(), **values)

    def test_approved_decision_preserves_provenance(self):
        result = self.review()
        self.assertEqual(
            (result.request_id, result.reviewer_id, result.decision),
            ("ar-1", "m1", AvailabilityStatus.APPROVED),
        )

    def test_declined_decision_can_record_manager_reason(self):
        result = self.review(
            decision=AvailabilityStatus.DECLINED,
            reason="Coverage constraint",
        )
        self.assertEqual(result.reason, "Coverage constraint")

    def test_foreign_request_venue_is_denied(self):
        with self.assertRaises(PermissionError):
            self.review(request(venue_id="v2"))

    def test_foreign_reviewer_venue_is_denied(self):
        with self.assertRaises(PermissionError):
            self.review(reviewer_venue_id="v2")

    def test_inactive_reviewer_is_denied(self):
        with self.assertRaises(PermissionError):
            self.review(reviewer_active=False)

    def test_missing_review_capability_is_denied(self):
        with self.assertRaises(PermissionError):
            self.review(has_review_capability=False)

    def test_only_pending_requests_can_be_reviewed(self):
        with self.assertRaises(ValueError):
            self.review(request(status=AvailabilityStatus.APPROVED))

    def test_invalid_availability_window_is_denied(self):
        with self.assertRaises(ValueError):
            self.review(request(ends_at=NOW))

    def test_naive_request_timestamp_is_denied(self):
        with self.assertRaises(ValueError):
            self.review(request(starts_at=datetime(2027, 1, 2)))

    def test_review_cannot_precede_request_creation(self):
        with self.assertRaises(ValueError):
            self.review(reviewed_at=NOW - timedelta(seconds=1))

    def test_pending_is_not_a_valid_review_decision(self):
        with self.assertRaises(ValueError):
            self.review(decision=AvailabilityStatus.PENDING)


if __name__ == "__main__":
    unittest.main()
