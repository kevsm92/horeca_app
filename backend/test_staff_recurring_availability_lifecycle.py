from datetime import datetime, timezone, timedelta
import unittest
from types import SimpleNamespace

from backend.staff_recurring_availability_lifecycle import withdraw_weekly_preference


class RecurringAvailabilityWithdrawalTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(
            authenticated=True, venue_id="venue-demo",
            staff_id="staff-demo", actor_id="staff-demo")
        self.current = {
            "preference_id": "pref-1", "venue_id": "venue-demo",
            "employee_id": "staff-demo", "status": "active", "revision": 3,
            "weekday": 0, "local_start": "09:00", "local_end": "12:00",
            "timezone": "Europe/Brussels",
        }
        self.now = datetime(2026, 12, 21, 2, 0, tzinfo=timezone(timedelta(hours=1)))

    def call_with(self, **overrides):
        args = dict(principal=self.principal, current=self.current,
                    expected_revision=3, event_id="evt-1", recorded_at=self.now)
        args.update(overrides)
        return withdraw_weekly_preference(**args)

    def test_withdrawal_is_revisioned_and_audited_in_utc(self):
        updated, event = self.call_with()
        self.assertEqual(updated["status"], "withdrawn")
        self.assertEqual(updated["revision"], 4)
        self.assertEqual(event["action"], "withdrawn")
        self.assertEqual(event["revision"], 4)
        self.assertEqual(event["recorded_at_utc"], "2026-12-21T01:00:00+00:00")
        self.assertEqual(self.current["status"], "active")

    def test_rejects_unauthenticated_principal(self):
        self.principal.authenticated = False
        with self.assertRaises(PermissionError):
            self.call_with()

    def test_rejects_cross_venue_or_employee_preference(self):
        for field, value in (("venue_id", "other"), ("employee_id", "other")):
            row = dict(self.current, **{field: value})
            with self.subTest(field=field), self.assertRaises(PermissionError):
                self.call_with(current=row)

    def test_rejects_stale_revision(self):
        with self.assertRaisesRegex(ValueError, "revision conflict"):
            self.call_with(expected_revision=2)

    def test_rejects_bool_as_revision(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            self.call_with(expected_revision=True)

    def test_rejects_already_withdrawn_preference(self):
        with self.assertRaisesRegex(ValueError, "only active"):
            self.call_with(current=dict(self.current, status="withdrawn"))

    def test_rejects_missing_event_id_and_naive_time(self):
        with self.assertRaisesRegex(ValueError, "event_id"):
            self.call_with(event_id=" ")
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            self.call_with(recorded_at=datetime(2026, 12, 21))

    def test_rejects_unknown_or_missing_identity(self):
        self.principal.staff_id = None
        with self.assertRaises(PermissionError):
            self.call_with()


if __name__ == "__main__":
    unittest.main()
