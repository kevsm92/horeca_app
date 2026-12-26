import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from backend.attendance_correction_decision import decide_attendance_correction

NOW = datetime(2026, 12, 26, 22, tzinfo=timezone.utc)
MANAGER = SimpleNamespace(authenticated=True, role="manager", venue_id="v1", actor_id="m1", staff_id="manager-staff")
REQUEST = {"request_id":"r1", "venue_id":"v1", "staff_id":"s1", "source_event_id":"p1",
           "proposed_occurred_at":NOW-timedelta(minutes=5), "status":"pending_review", "revision":1}
SOURCE = {"event_id":"p1", "venue_id":"v1", "staff_id":"s1", "event_type":"clock_in", "occurred_at":NOW}

def decide(**overrides):
    args = dict(principal=MANAGER, request=REQUEST, source_event=SOURCE, decision="approved",
                expected_revision=1, event_id="decision-1", occurred_at=NOW)
    args.update(overrides)
    return decide_attendance_correction(**args)

class AttendanceCorrectionDecisionTests(unittest.TestCase):
    def test_approval_creates_separate_adjustment_and_audit(self):
        before = dict(SOURCE)
        updated, event, adjustment = decide()
        self.assertEqual((updated["status"], updated["revision"]), ("approved", 2))
        self.assertEqual(event["actor_id"], "m1")
        self.assertEqual(adjustment["source_event_id"], "p1")
        self.assertEqual(SOURCE, before)

    def test_rejection_creates_no_adjustment(self):
        updated, event, adjustment = decide(decision="rejected")
        self.assertEqual(updated["status"], "rejected")
        self.assertIsNone(adjustment)
        self.assertEqual(event["action"], "rejected")

    def test_requires_manager_and_authenticated_principal(self):
        for p in (SimpleNamespace(authenticated=False, role="manager", venue_id="v1", actor_id="m1"),
                  SimpleNamespace(authenticated=True, role="staff", venue_id="v1", actor_id="m1")):
            with self.assertRaises(PermissionError):
                decide(principal=p)

    def test_enforces_venue_and_source_ownership(self):
        with self.assertRaises(PermissionError):
            decide(principal=SimpleNamespace(authenticated=True, role="manager", venue_id="v2", actor_id="m1"))
        with self.assertRaises(ValueError):
            decide(source_event=dict(SOURCE, staff_id="s2"))
        with self.assertRaises(ValueError):
            decide(source_event=dict(SOURCE, event_id="other"))

    def test_prevents_self_approval(self):
        p = SimpleNamespace(authenticated=True, role="manager", venue_id="v1", actor_id="s1-manager", staff_id="s1")
        with self.assertRaises(PermissionError):
            decide(principal=p)

    def test_rejects_stale_revision_and_non_pending_request(self):
        with self.assertRaisesRegex(ValueError, "revision conflict"):
            decide(expected_revision=2)
        with self.assertRaisesRegex(ValueError, "only pending"):
            decide(request=dict(REQUEST, status="approved"))

    def test_rejects_invalid_decision_and_naive_time(self):
        with self.assertRaises(ValueError):
            decide(decision="withdrawn")
        with self.assertRaises(ValueError):
            decide(occurred_at=datetime(2026, 12, 26))

    def test_output_is_allowlisted_and_inputs_are_not_mutated(self):
        before = dict(REQUEST)
        updated, event, adjustment = decide(request=dict(REQUEST, restricted_note="omit"))
        self.assertEqual(REQUEST, before)
        self.assertNotIn("restricted_note", updated)
        self.assertNotIn("occurred_at", adjustment)
        self.assertEqual(set(event), {"event_id","request_id","venue_id","staff_id","action","actor_id","occurred_at_utc","revision"})

if __name__ == "__main__":
    unittest.main()
