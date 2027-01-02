import unittest
from datetime import date, datetime, time, timezone
from types import SimpleNamespace

from backend.staff_recurring_availability import create_weekly_preference


class WeeklyAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="venue-demo",
            staff_id="staff-demo", actor_id="actor-demo")
        self.values = dict(principal=self.principal, preference_id="pref-demo",
            event_id="event-demo", weekday=0, local_start=time(9),
            local_end=time(17), timezone_name="Europe/Brussels",
            starts_on=date(2027, 1, 4), ends_on=None, label="Preferred hours",
            recorded_at=datetime(2026, 12, 21, 9, tzinfo=timezone.utc))

    def create(self, **changes):
        return create_weekly_preference(**(self.values | changes))

    def test_creates_advisory_employee_owned_template_and_audit_event(self):
        template, event = self.create()
        self.assertEqual(template["status"], "active")
        self.assertEqual(template["timezone"], "Europe/Brussels")
        self.assertEqual(template["employee_id"], "staff-demo")
        self.assertEqual(event["action"], "created")
        self.assertEqual(event["revision"], 1)
        self.assertEqual(event["recorded_at_utc"], "2026-12-21T09:00:00+00:00")

    def test_rejects_unauthenticated_principal(self):
        principal = SimpleNamespace(authenticated=False, venue_id="venue-demo",
                                    staff_id="staff-demo", actor_id="actor-demo")
        with self.assertRaisesRegex(PermissionError, "authentication"):
            self.create(principal=principal)

    def test_rejects_missing_trusted_venue_or_identity(self):
        principal = SimpleNamespace(authenticated=True, venue_id=None,
                                    staff_id="staff-demo", actor_id="actor-demo")
        with self.assertRaisesRegex(PermissionError, "trusted venue"):
            self.create(principal=principal)

    def test_rejects_invalid_weekday_and_overnight_window(self):
        with self.assertRaisesRegex(ValueError, "weekday"):
            self.create(weekday=True)
        with self.assertRaisesRegex(ValueError, "same day"):
            self.create(local_start=time(22), local_end=time(6))

    def test_rejects_timezone_aware_wall_clock_values(self):
        with self.assertRaisesRegex(ValueError, "without tzinfo"):
            self.create(local_start=time(9, tzinfo=timezone.utc))

    def test_rejects_unknown_timezone_and_invalid_effective_dates(self):
        with self.assertRaisesRegex(ValueError, "unknown IANA"):
            self.create(timezone_name="Mars/Olympus")
        with self.assertRaisesRegex(ValueError, "cannot precede"):
            self.create(ends_on=date(2027, 1, 3))

    def test_rejects_oversized_label_and_naive_audit_timestamp(self):
        with self.assertRaisesRegex(ValueError, "at most 80"):
            self.create(label="x" * 81)
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            self.create(recorded_at=datetime(2026, 12, 21, 9))

    def test_rejects_empty_identifiers(self):
        with self.assertRaisesRegex(ValueError, "event_id"):
            self.create(event_id=" ")


if __name__ == "__main__":
    unittest.main()
