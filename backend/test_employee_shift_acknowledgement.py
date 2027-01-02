import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from employee_shift_acknowledgement import acknowledge_shift


NOW = datetime(2026, 12, 27, 18, tzinfo=timezone.utc)
EMPLOYEE = SimpleNamespace(authenticated=True, venue_id="venue-a",
                           staff_id="staff-a", actor_id="actor-a")
SHIFT = {"id": "shift-a", "venue_id": "venue-a", "staff_id": "staff-a",
         "status": "published", "publication_revision": 4}


def acknowledge(**overrides):
    args = dict(shift=SHIFT, principal=EMPLOYEE,
                acknowledgement_id="ack-a", event_id="event-a",
                expected_publication_revision=4, acknowledged_at=NOW)
    args.update(overrides)
    return acknowledge_shift(**args)


class EmployeeShiftAcknowledgementTests(unittest.TestCase):
    def test_records_receipt_for_exact_published_revision(self):
        record, event = acknowledge()
        self.assertEqual(record["shift_id"], "shift-a")
        self.assertEqual(record["publication_revision"], 4)
        self.assertEqual(record["meaning"], "receipt_only_not_shift_acceptance")
        self.assertEqual(event["event_type"], "employee.shift.receipt_acknowledged")
        self.assertEqual(event["actor_id"], "actor-a")

    def test_does_not_mutate_shift(self):
        before = dict(SHIFT)
        acknowledge()
        self.assertEqual(SHIFT, before)

    def test_rejects_unauthenticated_or_missing_actor(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="venue-a",
                             staff_id="staff-a", actor_id="actor-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a",
                             staff_id="staff-a", actor_id=None),
        ):
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                acknowledge(principal=principal)

    def test_rejects_other_employee_or_venue(self):
        with self.assertRaises(PermissionError):
            acknowledge(principal=SimpleNamespace(
                authenticated=True, venue_id="venue-a", staff_id="staff-b",
                actor_id="actor-b"))
        with self.assertRaises(PermissionError):
            acknowledge(principal=SimpleNamespace(
                authenticated=True, venue_id="venue-b", staff_id="staff-a",
                actor_id="actor-a"))

    def test_rejects_draft_or_stale_revision(self):
        with self.assertRaises(ValueError):
            acknowledge(shift={**SHIFT, "status": "draft"})
        with self.assertRaises(RuntimeError):
            acknowledge(expected_publication_revision=3)

    def test_rejects_boolean_and_invalid_revision_values(self):
        for value in (True, False, 0, -1, 4.0, "4"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                acknowledge(expected_publication_revision=value)
        with self.assertRaises(ValueError):
            acknowledge(shift={**SHIFT, "publication_revision": True})

    def test_requires_ids_and_aware_timestamp(self):
        for field in ("acknowledgement_id", "event_id"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                acknowledge(**{field: " "})
        with self.assertRaises(ValueError):
            acknowledge(acknowledged_at=datetime(2026, 12, 27, 18))

    def test_normalizes_timestamp_to_utc(self):
        from datetime import timedelta
        from datetime import timezone as tz
        local = timezone(timedelta(hours=1))
        record, _ = acknowledge(acknowledged_at=NOW.astimezone(local))
        self.assertEqual(record["acknowledged_at"], NOW.isoformat())


if __name__ == "__main__":
    unittest.main()
