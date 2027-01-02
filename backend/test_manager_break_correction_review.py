import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from break_correction_requests import submit_request, decide_request
from manager_break_correction_review import pending_break_correction_reviews


class ManagerBreakCorrectionReviewTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a")
        self.own = submit_request(
            request_id="req-b", venue_id="venue-a", employee_id="staff-b",
            shift_id="shift-b", event_id="event-b",
            requested_occurred_at=self.now - timedelta(hours=2),
            reason="Kiosk was unavailable", submitted_at=self.now - timedelta(hours=1))
        self.older = submit_request(
            request_id="req-a", venue_id="venue-a", employee_id="staff-a",
            shift_id="shift-a", event_id="event-a",
            requested_occurred_at=self.now - timedelta(hours=4),
            reason="Missed break-end tap", submitted_at=self.now - timedelta(hours=3))
        self.foreign = submit_request(
            request_id="req-x", venue_id="venue-b", employee_id="staff-x",
            shift_id="shift-x", event_id="event-x",
            requested_occurred_at=self.now - timedelta(hours=1),
            reason="Foreign venue", submitted_at=self.now)

    def review(self, requests, **kwargs):
        return pending_break_correction_reviews(
            principal=kwargs.get("principal", self.manager), requests=requests,
            limit=kwargs.get("limit", 50))

    def test_pending_queue_is_oldest_first_and_venue_scoped(self):
        result = self.review([self.own, self.foreign, self.older])
        self.assertEqual([r["request_id"] for r in result["requests"]], ["req-a", "req-b"])
        self.assertEqual(result["data_scope"], "pending_break_correction_requests_for_manager_venue")
        self.assertEqual(result["semantics"], "review_queue_only_source_attendance_events_unchanged")

    def test_terminal_requests_are_not_in_pending_queue(self):
        decided = decide_request(self.older, approver_id="manager-2",
                                 decided_at=self.now, approve=False, note="Not corroborated")
        self.assertEqual([r["request_id"] for r in self.review([decided, self.own])["requests"]], ["req-b"])

    def test_manager_role_authentication_and_venue_required(self):
        principals = [
            SimpleNamespace(authenticated=False, role="manager", venue_id="venue-a"),
            SimpleNamespace(authenticated=True, role="staff", venue_id="venue-a"),
            SimpleNamespace(authenticated=True, role="manager", venue_id=None),
        ]
        for principal in principals:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                self.review([self.own], principal=principal)

    def test_limit_is_bounded_and_boolean_rejected(self):
        self.assertEqual(len(self.review([self.own, self.older], limit=1)["requests"]), 1)
        for limit in (0, 101, True, "2"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                self.review([], limit=limit)

    def test_duplicate_pending_id_and_naive_time_fail_closed(self):
        with self.assertRaises(ValueError):
            self.review([self.own, self.own])
        malformed = SimpleNamespace(**{**self.own.__dict__, "submitted_at": self.now.replace(tzinfo=None)})
        with self.assertRaisesRegex(ValueError, "submitted_at"):
            self.review([malformed])

    def test_queue_does_not_expose_decision_fields_or_claim_presence(self):
        row = self.review([self.own])["requests"][0]
        self.assertNotIn("status", row)
        self.assertNotIn("decided_by", row)
        self.assertNotIn("actual_presence", row)
        self.assertEqual(row["event_id"], "event-b")


if __name__ == "__main__":
    unittest.main()
