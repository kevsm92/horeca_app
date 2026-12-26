import unittest
from datetime import datetime, timedelta, timezone
from break_correction_requests import submit_request, decide_request, withdraw_request


class BreakCorrectionRequestTests(unittest.TestCase):
    def setUp(self):
        self.submitted = datetime(2026, 12, 11, 2, tzinfo=timezone.utc)
        self.requested = self.submitted - timedelta(minutes=10)

    def request(self):
        return submit_request(
            request_id="req-1", venue_id="venue-demo", employee_id="staff-a",
            shift_id="shift-1", event_id="event-1",
            requested_occurred_at=self.requested,
            reason="Kiosk clock was unavailable",
            submitted_at=self.submitted,
        )

    def test_submission_is_pending_and_does_not_change_event(self):
        item = self.request()
        self.assertEqual(item.status, "PENDING")
        self.assertEqual(item.event_id, "event-1")
        self.assertIsNone(item.decided_by)

    def test_employee_cannot_approve_own_request(self):
        with self.assertRaisesRegex(ValueError, "distinct manager"):
            decide_request(self.request(), approver_id="staff-a",
                           decided_at=self.submitted + timedelta(minutes=1),
                           approve=True, note="Reviewed")

    def test_manager_decision_is_provenanced(self):
        item = decide_request(self.request(), approver_id="manager-1",
                              decided_at=self.submitted + timedelta(minutes=1),
                              approve=True, note="Verified against kiosk log")
        self.assertEqual(item.status, "APPROVED")
        self.assertEqual(item.decided_by, "manager-1")
        self.assertEqual(item.event_id, "event-1")

    def test_rejection_is_explicit_and_terminal(self):
        item = decide_request(self.request(), approver_id="manager-1",
                              decided_at=self.submitted + timedelta(minutes=1),
                              approve=False, note="Insufficient evidence")
        self.assertEqual(item.status, "REJECTED")
        with self.assertRaisesRegex(ValueError, "already decided"):
            decide_request(item, approver_id="manager-2",
                           decided_at=self.submitted + timedelta(minutes=2),
                           approve=True, note="Changed mind")


    def test_employee_can_withdraw_own_pending_request_without_changing_event(self):
        original = self.request()
        withdrawn_at = self.submitted + timedelta(minutes=2)
        item = withdraw_request(original, employee_id="staff-a", withdrawn_at=withdrawn_at)
        self.assertEqual(item.status, "WITHDRAWN")
        self.assertEqual(item.withdrawn_at, withdrawn_at)
        self.assertEqual(item.event_id, original.event_id)
        self.assertEqual(original.status, "PENDING")

    def test_other_employee_cannot_withdraw_and_terminal_request_cannot_be_withdrawn(self):
        with self.assertRaisesRegex(ValueError, "only the requesting"):
            withdraw_request(self.request(), employee_id="staff-b",
                             withdrawn_at=self.submitted + timedelta(minutes=1))
        rejected = decide_request(self.request(), approver_id="manager-1",
                                  decided_at=self.submitted + timedelta(minutes=1),
                                  approve=False, note="Not supported")
        with self.assertRaisesRegex(ValueError, "not pending"):
            withdraw_request(rejected, employee_id="staff-a",
                             withdrawn_at=self.submitted + timedelta(minutes=2))

    def test_withdrawal_requires_aware_non_backdated_timestamp(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            withdraw_request(self.request(), employee_id="staff-a",
                             withdrawn_at=datetime(2026, 12, 11, 3))
        with self.assertRaisesRegex(ValueError, "cannot precede"):
            withdraw_request(self.request(), employee_id="staff-a",
                             withdrawn_at=self.submitted - timedelta(seconds=1))

    def test_missing_reason_or_naive_time_rejected(self):
        with self.assertRaisesRegex(ValueError, "required"):
            submit_request(request_id="r", venue_id="v", employee_id="e",
                           shift_id="s", event_id="x",
                           requested_occurred_at=self.requested, reason=" ",
                           submitted_at=self.submitted)
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            submit_request(request_id="r", venue_id="v", employee_id="e",
                           shift_id="s", event_id="x",
                           requested_occurred_at=datetime(2026, 12, 11),
                           reason="Correction", submitted_at=self.submitted)


    def test_reason_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "reason exceeds"):
            submit_request(request_id="r", venue_id="v", employee_id="e",
                           shift_id="s", event_id="x",
                           requested_occurred_at=self.requested,
                           reason="x" * 241, submitted_at=self.submitted)

    def test_decision_note_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "decision note exceeds"):
            decide_request(self.request(), approver_id="manager-1",
                           decided_at=self.submitted + timedelta(minutes=1),
                           approve=True, note="x" * 241)

    def test_blank_or_non_string_approver_is_rejected(self):
        for approver in ("", "   ", None):
            with self.subTest(approver=approver):
                with self.assertRaisesRegex(ValueError, "distinct manager"):
                    decide_request(self.request(), approver_id=approver,
                                   decided_at=self.submitted + timedelta(minutes=1),
                                   approve=True, note="Reviewed")

    def test_decision_requires_explicit_boolean(self):
        for value in (1, 0, "yes", None):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "explicit boolean"):
                    decide_request(self.request(), approver_id="manager-1",
                                   decided_at=self.submitted + timedelta(minutes=1),
                                   approve=value, note="Reviewed")


if __name__ == "__main__":
    unittest.main()
