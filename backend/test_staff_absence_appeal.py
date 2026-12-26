import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from staff_absence_appeal import submit_absence_appeal


class AbsenceAppealTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1", actor_id="a1")
        self.request = {"request_id": "r1", "venue_id": "v1", "staff_id": "s1",
                        "status": "rejected", "revision": 2, "diagnosis": "must not leak"}
        self.args = dict(principal=self.principal, request=self.request, appeal_id="ap1",
                         event_id="ev1", expected_request_revision=2,
                         reason_code="DATE_RANGE_ERROR",
                         occurred_at=datetime(2026, 12, 26, 3, tzinfo=timezone.utc))

    def test_creates_separate_appeal_and_attributed_event_without_mutating_rejection(self):
        original = dict(self.request)
        appeal, event = submit_absence_appeal(**self.args)
        self.assertEqual(self.request, original)
        self.assertEqual((appeal["status"], appeal["revision"]), ("pending_review", 1))
        self.assertEqual(appeal["rejected_request_revision"], 2)
        self.assertEqual(event["action"], "appeal_submitted")
        self.assertEqual(event["actor_id"], "a1")
        self.assertNotIn("diagnosis", str(appeal) + str(event))

    def test_authentication_and_employee_ownership_are_required(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="v1", staff_id="s1", actor_id="a1"),
            SimpleNamespace(authenticated=True, venue_id="v2", staff_id="s1", actor_id="a1"),
            SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s2", actor_id="a1"),
        ):
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                submit_absence_appeal(**dict(self.args, principal=principal))

    def test_only_rejected_requests_and_current_revision_can_be_appealed(self):
        with self.assertRaisesRegex(ValueError, "only rejected"):
            submit_absence_appeal(**dict(self.args, request=dict(self.request, status="approved")))
        with self.assertRaisesRegex(ValueError, "revision conflict"):
            submit_absence_appeal(**dict(self.args, expected_request_revision=1))

    def test_duplicate_appeal_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "already has an appeal"):
            submit_absence_appeal(**dict(self.args, request=dict(self.request, appeal_id="existing")))

    def test_request_identity_is_required(self):
        malformed = {k: v for k, v in self.request.items() if k != "request_id"}
        with self.assertRaisesRegex(ValueError, "request identity"):
            submit_absence_appeal(**dict(self.args, request=malformed))

    def test_reason_code_ids_and_timestamp_are_validated(self):
        for changes in (
            {"reason_code": "SICKNESS_DETAILS"},
            {"reason_code": []},
            {"appeal_id": " "},
            {"event_id": " "},
            {"occurred_at": datetime(2026, 12, 26)},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                submit_absence_appeal(**dict(self.args, **changes))


if __name__ == "__main__":
    unittest.main()
