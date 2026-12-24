import unittest
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from types import SimpleNamespace
from staff_availability import submit_availability, review_availability, withdraw_availability


class AvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 10, 7, tzinfo=timezone.utc)
        self.employee = SimpleNamespace(authenticated=True, venue_id="v1",
            staff_id="staff-1", actor_id="employee-1")
        self.manager = SimpleNamespace(authenticated=True, venue_id="v1",
            role="manager", actor_id="manager-1",
            capabilities=frozenset({"staff.availability.review"}))

    def submit(self, **kw):
        args = dict(venue_id="v1", staff_id="staff-1", principal=self.employee,
            starts_at=self.now + timedelta(days=2),
            ends_at=self.now + timedelta(days=2, hours=8),
            request_id="ar-1", event_id="evt-1", occurred_at=self.now)
        args.update(kw)
        return submit_availability(**args)

    def test_submit_creates_pending_preference_not_shift(self):
        request, event = self.submit()
        self.assertEqual(request["status"], "pending")
        self.assertEqual(request["revision"], 1)
        self.assertEqual(request["kind"], "unavailable")
        self.assertEqual(event["action"], "submitted")
        self.assertNotIn("shift_id", request)
        self.assertNotIn("diagnosis", request)

    def test_preferred_window_is_distinct_from_unavailability(self):
        request, event = self.submit(kind="preferred")
        self.assertEqual(request["kind"], "preferred")
        self.assertEqual(event["kind"], "preferred")
        self.assertEqual(request["status"], "pending")

    def test_unknown_or_untrusted_kind_rejected(self):
        for kind in ("sick", "leave", "PREFERRED", None, True, 1):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.submit(kind=kind)

    def test_employee_cannot_submit_for_another_staff_or_venue(self):
        with self.assertRaises(PermissionError):
            self.submit(staff_id="staff-2")
        with self.assertRaises(PermissionError):
            self.submit(venue_id="v2")

    def test_interval_must_be_valid_and_timezone_aware(self):
        with self.assertRaises(ValueError):
            self.submit(ends_at=self.now)
        with self.assertRaises(ValueError):
            self.submit(starts_at=datetime(2026, 12, 12))

    def test_nonexistent_dst_gap_wall_time_is_rejected(self):
        brussels = ZoneInfo("Europe/Brussels")
        with self.assertRaisesRegex(ValueError, "nonexistent"):
            self.submit(
                starts_at=datetime(2027, 3, 28, 2, 30, tzinfo=brussels),
                ends_at=datetime(2027, 3, 28, 4, 0, tzinfo=brussels),
            )

    def test_both_explicit_dst_fold_occurrences_remain_distinct_instants(self):
        brussels = ZoneInfo("Europe/Brussels")
        first = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=0)
        second = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=1)
        first_request, _ = self.submit(starts_at=first, ends_at=datetime(
            2026, 10, 25, 3, 30, tzinfo=brussels))
        second_request, _ = self.submit(starts_at=second, ends_at=datetime(
            2026, 10, 25, 3, 30, tzinfo=brussels))
        self.assertNotEqual(first_request["starts_at"], second_request["starts_at"])
        self.assertEqual(first_request["starts_at"], "2026-10-25T00:30:00+00:00")
        self.assertEqual(second_request["starts_at"], "2026-10-25T01:30:00+00:00")

    def test_manager_review_is_revisioned_and_attributed(self):
        request, _ = self.submit()
        accepted, event = review_availability(request=request,
            principal=self.manager, decision="accepted", expected_revision=1,
            event_id="evt-2", occurred_at=self.now)
        self.assertEqual((accepted["status"], accepted["revision"]), ("accepted", 2))
        self.assertEqual(event["actor_id"], "manager-1")

    def test_request_owner_cannot_review_own_availability(self):
        request, _ = self.submit()
        self_reviewing_manager = SimpleNamespace(authenticated=True, venue_id="v1",
            staff_id="staff-1", role="manager", actor_id="manager-1",
            capabilities=frozenset({"staff.availability.review"}))
        with self.assertRaisesRegex(PermissionError, "own availability"):
            review_availability(request=request, principal=self_reviewing_manager,
                decision="accepted", expected_revision=1, event_id="evt-self",
                occurred_at=self.now)

    def test_cross_venue_and_missing_capability_denied(self):
        request, _ = self.submit()
        other = SimpleNamespace(**{**vars(self.manager), "venue_id": "v2"})
        with self.assertRaises(PermissionError):
            review_availability(request=request, principal=other,
                decision="declined", expected_revision=1, event_id="e",
                occurred_at=self.now)
        no_cap = SimpleNamespace(**{**vars(self.manager), "capabilities": frozenset()})
        with self.assertRaises(PermissionError):
            review_availability(request=request, principal=no_cap,
                decision="declined", expected_revision=1, event_id="e",
                occurred_at=self.now)

    def test_stale_revision_and_second_review_rejected(self):
        request, _ = self.submit()
        with self.assertRaisesRegex(RuntimeError, "conflict"):
            review_availability(request=request, principal=self.manager,
                decision="declined", expected_revision=0, event_id="e",
                occurred_at=self.now)
        accepted, _ = review_availability(request=request, principal=self.manager,
            decision="accepted", expected_revision=1, event_id="e2",
            occurred_at=self.now)
        with self.assertRaises(ValueError):
            review_availability(request=accepted, principal=self.manager,
                decision="declined", expected_revision=2, event_id="e3",
                occurred_at=self.now)

    def test_withdraw_rejects_boolean_or_non_integer_revision_tokens(self):
        request, _ = self.submit()
        for revision in (True, False, 1.0, "1", 0, -1):
            with self.subTest(revision=revision):
                with self.assertRaises(ValueError):
                    withdraw_availability(request=request, principal=self.employee,
                        expected_revision=revision, event_id="evt-invalid",
                        occurred_at=self.now)

    def test_review_rejects_boolean_or_non_integer_revision_tokens(self):
        request, _ = self.submit()
        for revision in (True, False, 1.0, "1", 0, -1):
            with self.subTest(revision=revision):
                with self.assertRaises(ValueError):
                    review_availability(request=request, principal=self.manager,
                        decision="accepted", expected_revision=revision,
                        event_id="evt-invalid", occurred_at=self.now)

    def test_employee_can_withdraw_only_own_pending_request(self):
        request, _ = self.submit()
        withdrawn, event = withdraw_availability(request=request,
            principal=self.employee, expected_revision=1, event_id="evt-3",
            occurred_at=self.now)
        self.assertEqual(withdrawn["status"], "withdrawn")
        self.assertEqual(event["action"], "withdrawn")
        with self.assertRaises(ValueError):
            withdraw_availability(request=withdrawn, principal=self.employee,
                expected_revision=2, event_id="evt-4", occurred_at=self.now)

    def test_venue_iana_timezone_is_preserved_separately_from_utc_instants(self):
        brussels = ZoneInfo("Europe/Brussels")
        request, _ = self.submit(
            starts_at=datetime(2027, 1, 4, 9, 0, tzinfo=brussels),
            ends_at=datetime(2027, 1, 4, 17, 0, tzinfo=brussels),
            venue_timezone="Europe/Brussels",
        )
        self.assertEqual(request["timezone"], "Europe/Brussels")
        self.assertEqual(request["starts_at"], "2027-01-04T08:00:00+00:00")

    def test_unknown_or_blank_venue_timezone_is_rejected(self):
        for value in ("", "Mars/Olympus", None, 42):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.submit(venue_timezone=value)


if __name__ == "__main__":
    unittest.main()
