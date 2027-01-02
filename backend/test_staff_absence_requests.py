import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from staff_absence_requests import submit_absence_request


class AbsenceRequestSubmissionTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="venue-a",
                                         staff_id="staff-a", actor_id="actor-a")
        self.args = dict(principal=self.principal, venue_id="venue-a", staff_id="staff-a",
                         request_id="abs-1", event_id="evt-1", start_date="2026-12-28",
                         end_date="2026-12-29",
                         occurred_at=datetime(2026, 12, 25, 21, tzinfo=timezone.utc))

    def test_submit_creates_pending_request_and_attributed_event(self):
        request, event = submit_absence_request(**self.args)
        self.assertEqual(request["status"], "pending_review")
        self.assertEqual(request["revision"], 1)
        self.assertEqual(event["action"], "submitted")
        self.assertEqual(event["actor_id"], "actor-a")
        self.assertEqual(event["occurred_at_utc"], "2026-12-25T21:00:00+00:00")

    def test_no_medical_or_free_text_fields_are_accepted_or_returned(self):
        request, event = submit_absence_request(**self.args)
        forbidden = {"diagnosis", "symptoms", "certificate", "medical_note", "reason"}
        self.assertTrue(forbidden.isdisjoint(request))
        self.assertTrue(forbidden.isdisjoint(event))

    def test_unauthenticated_or_missing_actor_is_denied(self):
        principals = (
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a"),
        )
        for principal in principals:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                submit_absence_request(**dict(self.args, principal=principal))

    def test_cross_venue_and_other_employee_submission_are_denied(self):
        with self.assertRaises(PermissionError):
            submit_absence_request(**dict(self.args, venue_id="venue-b"))
        with self.assertRaises(PermissionError):
            submit_absence_request(**dict(self.args, staff_id="staff-b"))

    def test_invalid_or_reversed_dates_are_rejected(self):
        for changes in ({"start_date": "28/12/2026"},
                        {"start_date": "2026-12-30", "end_date": "2026-12-29"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                submit_absence_request(**dict(self.args, **changes))

    def test_timezone_naive_event_time_is_rejected(self):
        with self.assertRaises(ValueError):
            submit_absence_request(**dict(self.args, occurred_at=datetime(2026, 12, 25, 21)))

    def test_long_interval_and_blank_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            submit_absence_request(**dict(self.args, start_date="2026-01-01", end_date="2027-01-03"))
        with self.assertRaises(ValueError):
            submit_absence_request(**dict(self.args, request_id=" "))


if __name__ == "__main__":
    unittest.main()
