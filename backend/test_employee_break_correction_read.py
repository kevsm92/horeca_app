import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from backend.break_correction_requests import submit_request, decide_request, withdraw_request
from backend.employee_break_correction_read import employee_break_correction_requests


class EmployeeBreakCorrectionReadTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 25, 9, tzinfo=timezone.utc)
        self.employee = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")
        self.own = submit_request(
            request_id="own-1", venue_id="venue-a", employee_id="staff-a",
            shift_id="shift-a", event_id="event-a",
            requested_occurred_at=self.now - timedelta(minutes=20),
            reason="Kiosk terminal was unavailable", submitted_at=self.now - timedelta(minutes=10))
        self.older = submit_request(
            request_id="own-older", venue_id="venue-a", employee_id="staff-a",
            shift_id="shift-old", event_id="event-old",
            requested_occurred_at=self.now - timedelta(hours=2),
            reason="Missed break end tap", submitted_at=self.now - timedelta(hours=1))
        self.foreign_employee = submit_request(
            request_id="other-staff", venue_id="venue-a", employee_id="staff-b",
            shift_id="shift-b", event_id="event-b",
            requested_occurred_at=self.now - timedelta(minutes=5),
            reason="Other employee", submitted_at=self.now - timedelta(minutes=1))
        self.foreign_venue = submit_request(
            request_id="other-venue", venue_id="venue-b", employee_id="staff-a",
            shift_id="shift-c", event_id="event-c",
            requested_occurred_at=self.now - timedelta(minutes=4),
            reason="Other venue", submitted_at=self.now)

    def test_self_read_is_newest_first_and_does_not_expose_reviewer_identity(self):
        decided = decide_request(self.older, approver_id="manager-a",
                                  decided_at=self.now, approve=False, note="Not corroborated")
        result = employee_break_correction_requests(
            principal=self.employee, requests=[decided, self.own, self.foreign_employee, self.foreign_venue])
        self.assertEqual(result["data_scope"], "own_break_correction_requests_only")
        self.assertEqual(result["semantics"], "proposal_does_not_change_attendance_event")
        self.assertEqual([r["request_id"] for r in result["requests"]], ["own-1", "own-older"])
        self.assertEqual(result["requests"][1]["status"], "REJECTED")
        self.assertEqual(result["requests"][1]["decision_note"], "Not corroborated")
        self.assertNotIn("decided_by", result["requests"][1])
        self.assertNotIn("venue_id", result["requests"][1])
        self.assertNotIn("employee_id", result["requests"][1])

    def test_limit_is_bounded_and_empty_is_valid(self):
        result = employee_break_correction_requests(
            principal=self.employee, requests=[self.older, self.own], limit=1)
        self.assertEqual(len(result["requests"]), 1)
        self.assertEqual(result["requests"][0]["request_id"], "own-1")
        empty = employee_break_correction_requests(
            principal=self.employee, requests=[self.foreign_employee, self.foreign_venue])
        self.assertEqual(empty["requests"], [])
        for limit in (0, 101, True, "2"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                employee_break_correction_requests(
                    principal=self.employee, requests=[], limit=limit)

    def test_authentication_and_server_derived_identity_are_required(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a"),
            SimpleNamespace(authenticated=True, venue_id=None, staff_id="staff-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None),
        ):
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                employee_break_correction_requests(principal=principal, requests=[self.own])

    def test_withdrawal_is_visible_but_still_only_a_proposal(self):
        withdrawn = withdraw_request(self.own, employee_id="staff-a", withdrawn_at=self.now)
        row = employee_break_correction_requests(
            principal=self.employee, requests=[withdrawn])["requests"][0]
        self.assertEqual(row["status"], "WITHDRAWN")
        self.assertIsNotNone(row["withdrawn_at"])
        self.assertEqual(row["event_id"], "event-a")

    def test_naive_timestamps_and_unknown_status_fail_closed(self):
        malformed = SimpleNamespace(**{**self.own.__dict__, "submitted_at": datetime(2026, 12, 25, 9)})
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            employee_break_correction_requests(principal=self.employee, requests=[malformed])
        unknown = SimpleNamespace(**{**self.own.__dict__, "status": "AUTO_FIXED"})
        with self.assertRaisesRegex(ValueError, "unsupported"):
            employee_break_correction_requests(principal=self.employee, requests=[unknown])


if __name__ == "__main__":
    unittest.main()
