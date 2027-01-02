"""Focused employee attendance self-read tests."""
import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from backend.employee_attendance_read import employee_attendance_read

UTC = timezone.utc
NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)
P = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1")
EVENT = {"event_id":"e1","venue_id":"v1","staff_id":"s1","event_type":"clock_in",
         "occurred_at":NOW,"recorded_at":NOW,"device_id":"secret-device"}
ADJ = {"venue_id":"v1","staff_id":"s1","original_event_id":"e1",
       "decision_id":"d1","request_id":"r1","corrected_at":NOW+timedelta(minutes=5)}
DEC = {"decision_id":"d1","venue_id":"v1","request_id":"r1","decision":"approved",
       "manager_id":"manager-private","reason":"private HR note"}

def read(**kw):
    args=dict(principal=P,events=[EVENT],adjustments=[ADJ],decisions=[DEC],
              start_at=NOW-timedelta(days=1),end_at=NOW+timedelta(days=1),
              generated_at=NOW,limit=200)
    args.update(kw)
    return employee_attendance_read(**args)

class EmployeeAttendanceReadTests(unittest.TestCase):
    def test_returns_own_record_and_approved_effective_time(self):
        item=read()["events"][0]
        self.assertEqual(item["correction_status"],"approved")
        self.assertEqual(item["original_occurred_at"],NOW.isoformat())
        self.assertEqual(item["effective_occurred_at"],ADJ["corrected_at"].isoformat())

    def test_omits_device_and_manager_hr_details(self):
        item=read()["events"][0]
        self.assertNotIn("device_id",item)
        self.assertNotIn("manager_id",item)
        self.assertNotIn("reason",item)

    def test_cross_venue_and_other_employee_events_are_not_disclosed(self):
        other=dict(EVENT,event_id="other",venue_id="v2",staff_id="s2")
        self.assertEqual(len(read(events=[EVENT,other])["events"]),1)

    def test_authentication_and_trusted_identity_required(self):
        for principal in (SimpleNamespace(authenticated=False,venue_id="v1",staff_id="s1"),
                          SimpleNamespace(authenticated=True,venue_id=None,staff_id="s1"),
                          SimpleNamespace(authenticated=True,venue_id="v1",staff_id=None)):
            with self.assertRaises(PermissionError):
                read(principal=principal)

    def test_unapproved_or_mismatched_correction_fails_closed(self):
        with self.assertRaises(ValueError):
            read(decisions=[dict(DEC,decision="pending")])
        with self.assertRaises(ValueError):
            read(decisions=[dict(DEC,request_id="different")])

    def test_duplicate_correction_for_event_rejected(self):
        with self.assertRaises(ValueError):
            read(adjustments=[ADJ,dict(ADJ,decision_id="d2")],
                 decisions=[DEC,dict(DEC,decision_id="d2")])

    def test_invalid_window_and_limit_rejected(self):
        with self.assertRaises(ValueError):
            read(start_at=NOW,end_at=NOW)
        with self.assertRaises(ValueError):
            read(limit=True)
        with self.assertRaises(ValueError):
            read(end_at=NOW+timedelta(days=94))

    def test_read_does_not_mutate_source(self):
        before=dict(EVENT)
        read()
        self.assertEqual(EVENT,before)

if __name__ == "__main__":
    unittest.main()
