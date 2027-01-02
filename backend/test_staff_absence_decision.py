import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from staff_absence_decision import decide_absence_request


class AbsenceDecisionTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="v1", actor_id="m1")
        self.request = {"request_id": "a1", "venue_id": "v1", "staff_id": "s1",
                        "start_date": "2026-12-28", "end_date": "2026-12-29",
                        "status": "pending_review", "revision": 1, "restricted_note": "omit"}
        self.args = dict(principal=self.manager, request=self.request, decision="approved",
                         expected_revision=1, event_id="e1",
                         occurred_at=datetime(2026, 12, 26, tzinfo=timezone.utc))

    def test_approval_is_attributed_and_revisioned(self):
        updated, event = decide_absence_request(**self.args)
        self.assertEqual((updated["status"], updated["revision"]), ("approved", 2))
        self.assertEqual((updated["decided_by"], event["actor_id"]), ("m1", "m1"))
        self.assertNotIn("restricted_note", updated)

    def test_rejection_is_supported(self):
        updated, event = decide_absence_request(**dict(self.args, decision="rejected"))
        self.assertEqual(updated["status"], "rejected")
        self.assertEqual(event["action"], "rejected")

    def test_authentication_role_and_venue_are_enforced(self):
        for principal in (
            SimpleNamespace(authenticated=False, role="manager", venue_id="v1", actor_id="m1"),
            SimpleNamespace(authenticated=True, role="staff", venue_id="v1", actor_id="m1"),
            SimpleNamespace(authenticated=True, role="manager", venue_id="v2", actor_id="m1"),
        ):
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                decide_absence_request(**dict(self.args, principal=principal))

    def test_stale_revision_and_non_pending_request_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "revision conflict"):
            decide_absence_request(**dict(self.args, expected_revision=2))
        with self.assertRaisesRegex(ValueError, "only pending"):
            decide_absence_request(**dict(self.args, request=dict(self.request, status="approved")))

    def test_invalid_decision_and_naive_time_are_rejected(self):
        with self.assertRaises(ValueError):
            decide_absence_request(**dict(self.args, decision="withdrawn"))
        with self.assertRaises(ValueError):
            decide_absence_request(**dict(self.args, occurred_at=datetime(2026, 12, 26)))

    def test_input_is_not_mutated_and_output_is_allowlisted(self):
        before = dict(self.request)
        updated, _ = decide_absence_request(**self.args)
        self.assertEqual(self.request, before)
        self.assertEqual(set(updated), {"request_id", "venue_id", "staff_id", "start_date",
                         "end_date", "status", "revision", "decided_by", "decided_at_utc"})


if __name__ == "__main__":
    unittest.main()
