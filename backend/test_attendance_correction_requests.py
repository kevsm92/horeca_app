import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from backend.attendance_correction_requests import submit_attendance_correction

UTC = timezone.utc
NOW = datetime(2026, 12, 26, 21, tzinfo=UTC)
P = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a")
E = {"event_id":"punch-1", "venue_id":"venue-a", "staff_id":"staff-a",
     "event_type":"clock_in", "occurred_at":NOW, "device_id":"private-device"}

def submit(**kw):
    args = dict(principal=P, source_event=E, request_id="req-1",
                proposed_occurred_at=NOW-timedelta(minutes=7),
                reason_code="MISSED_PUNCH", submitted_at=NOW)
    args.update(kw)
    return submit_attendance_correction(**args)

class AttendanceCorrectionRequestTests(unittest.TestCase):
    def test_creates_pending_proposal_without_mutating_source(self):
        before = dict(E)
        req, event = submit()
        self.assertEqual(req.status, "pending_review")
        self.assertEqual(req.proposed_occurred_at, NOW-timedelta(minutes=7))
        self.assertEqual(event["action"], "attendance_correction_submitted")
        self.assertEqual(E, before)

    def test_requires_authenticated_principal(self):
        p = SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a")
        with self.assertRaises(PermissionError):
            submit(principal=p)

    def test_requires_trusted_actor_and_venue_employee_identity(self):
        for p in (SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id=None),
                  SimpleNamespace(authenticated=True, venue_id=None, staff_id="staff-a", actor_id="actor-a")):
            with self.assertRaises((PermissionError, ValueError)):
                submit(principal=p)

    def test_rejects_foreign_venue_or_employee_event(self):
        for event in (dict(E, venue_id="venue-b"), dict(E, staff_id="staff-b")):
            with self.assertRaises(PermissionError):
                submit(source_event=event)

    def test_reason_code_is_allowlisted_and_no_free_text_is_accepted(self):
        for reason in ("MEDICAL", "please fix my hours", ""):
            with self.assertRaises(ValueError):
                submit(reason_code=reason)

    def test_rejects_unknown_event_types(self):
        with self.assertRaises(ValueError):
            submit(source_event=dict(E, event_type="manual_override"))

    def test_requires_timezone_aware_times(self):
        with self.assertRaises(ValueError):
            submit(proposed_occurred_at=datetime(2026, 12, 26, 20))
        with self.assertRaises(ValueError):
            submit(submitted_at=datetime(2026, 12, 26, 21))

    def test_request_and_audit_event_use_server_scope(self):
        req, event = submit(source_event=dict(E, device_id="should-not-copy"))
        self.assertEqual((req.venue_id, req.staff_id), ("venue-a", "staff-a"))
        self.assertNotIn("device_id", event)
        self.assertEqual(event["actor_id"], "actor-a")
        self.assertEqual(req.revision, 1)

if __name__ == "__main__":
    unittest.main()
