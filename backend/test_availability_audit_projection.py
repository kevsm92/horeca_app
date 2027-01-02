import unittest
from types import SimpleNamespace
from backend.availability_audit_projection import employee_availability_timeline


class EmployeeAvailabilityTimelineTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1")
        self.requests = [
            {"venue_id": "v1", "staff_id": "s1", "request_id": "r1"},
            {"venue_id": "v1", "staff_id": "s2", "request_id": "r2"},
            {"venue_id": "v2", "staff_id": "s1", "request_id": "r3"},
        ]
        self.events = [
            {"event_id": "e2", "request_id": "r1", "venue_id": "v1",
             "actor_id": "manager-secret", "action": "accepted", "from_status": "pending",
             "to_status": "accepted", "request_revision": 2,
             "occurred_at_utc": "2026-12-24T11:00:00+01:00", "internal_note": "private"},
            {"event_id": "e1", "request_id": "r1", "venue_id": "v1",
             "actor_id": "employee-secret", "action": "submitted", "from_status": None,
             "to_status": "pending", "request_revision": 1,
             "occurred_at_utc": "2026-12-24T09:00:00Z"},
            {"event_id": "foreign-staff", "request_id": "r2", "venue_id": "v1",
             "action": "declined", "request_revision": 2, "occurred_at_utc": "bad"},
            {"event_id": "foreign-venue", "request_id": "r3", "venue_id": "v2",
             "action": "declined", "request_revision": 2, "occurred_at_utc": "bad"},
        ]

    def call_projection(self, **changes):
        args = dict(principal=self.principal, venue_id="v1", staff_id="s1",
                    availability_requests=self.requests, audit_events=self.events)
        args.update(changes)
        return employee_availability_timeline(**args)

    def test_returns_only_owned_request_events_in_absolute_time_order(self):
        result = self.call_projection()
        self.assertEqual([e["event_id"] for e in result["events"]], ["e1", "e2"])
        self.assertEqual(result["data_scope"], "own_availability_audit_only")

    def test_projection_excludes_actor_and_internal_metadata(self):
        events = self.call_projection()["events"]
        self.assertNotIn("actor_id", events[0])
        self.assertNotIn("internal_note", events[1])

    def test_authentication_venue_and_employee_identity_are_required(self):
        self.principal.authenticated = False
        with self.assertRaises(PermissionError): self.call_projection()
        self.principal.authenticated = True
        with self.assertRaises(PermissionError): self.call_projection(venue_id="v2")
        with self.assertRaises(PermissionError): self.call_projection(staff_id="s2")

    def test_duplicate_event_ids_fail_closed_for_owned_records(self):
        duplicate = self.events[:2] + [dict(self.events[0])]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.call_projection(audit_events=duplicate)

    def test_owned_event_requires_aware_timestamp(self):
        bad = [dict(self.events[0], occurred_at_utc="2026-12-24T10:00:00")]
        with self.assertRaisesRegex(ValueError, "timezone"):
            self.call_projection(audit_events=bad)

    def test_owned_event_requires_valid_action_and_revision(self):
        for changes in ({"action": "approved"}, {"request_revision": True}, {"request_revision": 0}):
            with self.assertRaises(ValueError):
                self.call_projection(audit_events=[dict(self.events[0], **changes)])

    def test_foreign_events_are_ignored_before_payload_validation(self):
        result = self.call_projection(audit_events=[self.events[2], self.events[3]])
        self.assertEqual(result["events"], [])

    def test_request_list_and_event_list_must_be_sequences(self):
        with self.assertRaises(ValueError): self.call_projection(availability_requests=None)
        with self.assertRaises(ValueError): self.call_projection(audit_events=None)


if __name__ == "__main__":
    unittest.main()
