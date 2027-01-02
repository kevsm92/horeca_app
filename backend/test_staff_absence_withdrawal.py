import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from staff_absence_withdrawal import withdraw_absence_request


class AbsenceWithdrawalTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1", actor_id="a1")
        self.request = {"request_id": "r1", "venue_id": "v1", "staff_id": "s1",
                        "start_date": "2026-12-28", "end_date": "2026-12-29",
                        "status": "pending_review", "revision": 3,
                        "diagnosis": "must not leak", "medical_note": "restricted"}
        self.args = dict(principal=self.principal, request=self.request,
                         expected_revision=3, event_id="ev1",
                         occurred_at=datetime(2026, 12, 26, 7, tzinfo=timezone.utc))

    def test_withdrawal_is_revisioned_attributed_and_non_mutating(self):
        original = dict(self.request)
        updated, event = withdraw_absence_request(**self.args)
        self.assertEqual(self.request, original)
        self.assertEqual((updated["status"], updated["revision"]), ("withdrawn", 4))
        self.assertEqual(updated["withdrawn_by"], "a1")
        self.assertEqual(event["action"], "withdrawn")
        self.assertEqual(event["actor_id"], "a1")
        self.assertEqual(event["occurred_at_utc"], "2026-12-26T07:00:00+00:00")
        self.assertNotIn("diagnosis", str(updated) + str(event))
        self.assertNotIn("medical_note", str(updated) + str(event))

    def test_authentication_trusted_identity_venue_and_ownership_required(self):
        principals = (
            SimpleNamespace(authenticated=False, venue_id="v1", staff_id="s1", actor_id="a1"),
            SimpleNamespace(authenticated=True, venue_id="v2", staff_id="s1", actor_id="a1"),
            SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s2", actor_id="a1"),
            SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1"),
        )
        for principal in principals:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                withdraw_absence_request(**dict(self.args, principal=principal))

    def test_only_pending_requests_can_be_withdrawn(self):
        for status in ("approved", "rejected", "withdrawn", "reported"):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "only pending"):
                withdraw_absence_request(**dict(self.args, request=dict(self.request, status=status)))

    def test_stale_or_invalid_revision_is_rejected(self):
        for revision in (2, True, 0, "3"):
            with self.subTest(revision=revision), self.assertRaisesRegex(ValueError, "revision conflict"):
                withdraw_absence_request(**dict(self.args, expected_revision=revision))

    def test_malformed_identity_dates_event_and_naive_time_are_rejected(self):
        cases = (
            {"request": dict(self.request, request_id=" ")},
            {"request": dict(self.request, start_date="28/12/2026")},
            {"request": dict(self.request, end_date="2026-12-01")},
            {"event_id": " "},
            {"occurred_at": datetime(2026, 12, 26, 7)},
        )
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                withdraw_absence_request(**dict(self.args, **changes))

    def test_output_is_allowlisted_and_has_no_medical_or_free_text_fields(self):
        updated, event = withdraw_absence_request(**self.args)
        self.assertEqual(set(updated), {"request_id", "venue_id", "staff_id", "start_date",
                         "end_date", "status", "revision", "withdrawn_by", "withdrawn_at_utc"})
        self.assertEqual(set(event), {"event_id", "request_id", "venue_id", "staff_id",
                         "action", "actor_id", "occurred_at_utc", "revision"})


if __name__ == "__main__":
    unittest.main()
