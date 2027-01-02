import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

from backend.attendance_correction_withdrawal import withdraw_attendance_correction


class AttendanceCorrectionWithdrawalTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a"
        )
        self.request = {
            "request_id": "corr-1", "venue_id": "venue-a", "staff_id": "staff-a",
            "source_event_id": "punch-1", "status": "pending_review", "revision": 2,
            "reason_code": "MISSED_PUNCH",
        }
        self.when = datetime(2026, 12, 27, 21, 0, tzinfo=timezone(timedelta(hours=1)))

    def call_withdraw(self, **overrides):
        args = dict(principal=self.principal, request=self.request, expected_revision=2,
                    event_id="withdraw-1", withdrawn_at=self.when)
        args.update(overrides)
        return withdraw_attendance_correction(**args)

    def test_owner_withdrawal_is_a_separate_revision_and_audit_event(self):
        updated, event, changed = self.call_withdraw()
        self.assertTrue(changed)
        self.assertEqual(updated["status"], "withdrawn")
        self.assertEqual(updated["revision"], 3)
        self.assertEqual(updated["source_event_id"], "punch-1")
        self.assertEqual(event["action"], "attendance_correction_withdrawn")
        self.assertEqual(event["actor_id"], "actor-a")
        self.assertEqual(updated["withdrawn_at_utc"], "2026-12-27T20:00:00+00:00")
        self.assertEqual(self.request["status"], "pending_review")

    def test_exact_replay_is_idempotent(self):
        updated, _, _ = self.call_withdraw()
        replay, event, changed = self.call_withdraw(request=updated, expected_revision=3)
        self.assertFalse(changed)
        self.assertEqual(replay, updated)
        self.assertEqual(event["event_id"], "withdraw-1")

    def test_other_employee_or_venue_is_denied(self):
        foreign = dict(self.request, venue_id="venue-b")
        with self.assertRaises(PermissionError):
            self.call_withdraw(request=foreign)
        foreign = dict(self.request, staff_id="staff-b")
        with self.assertRaises(PermissionError):
            self.call_withdraw(request=foreign)

    def test_authentication_and_trusted_actor_are_required(self):
        with self.assertRaises(PermissionError):
            self.call_withdraw(principal=SimpleNamespace(authenticated=False))
        with self.assertRaises(PermissionError):
            self.call_withdraw(principal=SimpleNamespace(
                authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id=""
            ))

    def test_stale_revision_and_non_pending_state_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "revision conflict"):
            self.call_withdraw(expected_revision=1)
        with self.assertRaisesRegex(ValueError, "only pending"):
            self.call_withdraw(request=dict(self.request, status="approved"))

    def test_timestamp_must_be_aware(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            self.call_withdraw(withdrawn_at=datetime(2026, 12, 27, 20, 0))

    def test_invalid_revision_and_event_id_rejected(self):
        with self.assertRaises(ValueError):
            self.call_withdraw(expected_revision=True)
        with self.assertRaises(ValueError):
            self.call_withdraw(event_id=" ")

    def test_changed_replay_cannot_be_reinterpreted(self):
        updated, _, _ = self.call_withdraw()
        with self.assertRaisesRegex(ValueError, "already been withdrawn"):
            self.call_withdraw(request=updated, expected_revision=3, event_id="other-event")

if __name__ == "__main__":
    unittest.main()
