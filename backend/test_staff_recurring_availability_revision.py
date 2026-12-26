import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from backend.staff_recurring_availability_revision import revise_weekly_preference


class RecurringPreferenceRevisionTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="venue-a",
                                         staff_id="staff-a", actor_id="actor-a")
        self.current = {"preference_id": "pref-a", "venue_id": "venue-a",
                        "employee_id": "staff-a", "weekday": 1,
                        "local_start": "09:00", "local_end": "17:00",
                        "timezone": "Europe/Brussels", "starts_on": "2027-01-05",
                        "ends_on": None, "label": "Morning", "status": "active",
                        "revision": 2}
        self.args = dict(principal=self.principal, current=self.current,
                         expected_revision=2, event_id="event-3",
                         changes={"local_start": "10:00"},
                         recorded_at=datetime(2026, 12, 22, 1, tzinfo=timezone.utc))

    def test_owner_revision_update_returns_new_revision_and_audit_event(self):
        updated, event = revise_weekly_preference(**self.args)
        self.assertEqual(updated["revision"], 3)
        self.assertEqual(updated["local_start"], "10:00")
        self.assertEqual(self.current["local_start"], "09:00")
        self.assertEqual(event["previous_revision"], 2)
        self.assertEqual(event["action"], "revised")

    def test_stale_revision_conflicts(self):
        with self.assertRaisesRegex(RuntimeError, "revision conflict"):
            revise_weekly_preference(**(self.args | {"expected_revision": 1}))

    def test_other_employee_or_venue_is_denied(self):
        principal = SimpleNamespace(authenticated=True, venue_id="venue-b",
                                     staff_id="staff-a", actor_id="actor-a")
        with self.assertRaises(PermissionError):
            revise_weekly_preference(**(self.args | {"principal": principal}))

    def test_immutable_timezone_and_identity_cannot_change(self):
        with self.assertRaisesRegex(ValueError, "immutable"):
            revise_weekly_preference(**(self.args | {"changes": {"timezone": "UTC"}}))

    def test_invalid_interval_and_date_order_are_rejected(self):
        with self.assertRaises(ValueError):
            revise_weekly_preference(**(self.args | {"changes": {"local_end": "08:00"}}))
        with self.assertRaises(ValueError):
            revise_weekly_preference(**(self.args | {"changes": {"ends_on": "2027-01-01"}}))

    def test_revocation_is_audited_and_cannot_be_revised_again(self):
        updated, event = revise_weekly_preference(**(self.args | {"changes": {"status": "revoked"}}))
        self.assertEqual((updated["status"], event["action"]), ("revoked", "revoked"))
        with self.assertRaises(ValueError):
            revise_weekly_preference(**(self.args | {"current": updated,
                "expected_revision": 3, "event_id": "event-4"}))


if __name__ == "__main__":
    unittest.main()
