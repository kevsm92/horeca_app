import unittest
from datetime import datetime, timezone, timedelta
from backend.effective_attendance_projection import (
    project_effective_attendance, ProjectionIntegrityError,
)

UTC = timezone.utc
T0 = datetime(2026, 12, 24, 8, 0, tzinfo=UTC)

def event(eid, kind, minute):
    at = T0 + timedelta(minutes=minute)
    return {"event_id": eid, "venue_id": "v1", "staff_id": "s1",
            "event_type": kind, "occurred_at": at.isoformat(),
            "recorded_at": at.isoformat(), "source": "venue_kiosk",
            "schema_version": 1}

def project(events, adjustments=(), decisions=()):
    return project_effective_attendance(
        venue_id="v1", staff_id="s1", source_events=events,
        adjustments=adjustments, decisions=decisions, generated_at=T0)

class EffectiveProjectionTests(unittest.TestCase):
    def test_no_adjustment_preserves_original_instant(self):
        result = project([event("in", "clock_in", 0)])
        self.assertEqual(result["effective_events"][0]["effective_at"], T0)
        self.assertEqual(result["source_events"][0]["occurred_at"], T0)
        self.assertEqual(result["attendance_state"], "working")

    def test_approved_adjustment_changes_projection_not_source(self):
        original = event("in", "clock_in", 0)
        adjustment = {"adjustment_id":"a1","request_id":"r1","decision_id":"d1",
                      "venue_id":"v1","staff_id":"s1","original_event_id":"in",
                      "corrected_at":(T0-timedelta(minutes=5)).isoformat()}
        decision = {"decision_id":"d1","request_id":"r1","venue_id":"v1",
                    "manager_id":"m1","decision":"approved","decided_at":T0.isoformat(),
                    "reason":"verified kiosk outage"}
        result = project([original], [adjustment], [decision])
        self.assertEqual(result["effective_events"][0]["effective_at"], T0-timedelta(minutes=5))
        self.assertEqual(result["source_events"][0]["occurred_at"], T0)
        self.assertEqual(original["occurred_at"], T0.isoformat())

    def test_duplicate_adjustments_fail_closed(self):
        a = {"adjustment_id":"a1","request_id":"r1","decision_id":"d1",
             "venue_id":"v1","staff_id":"s1","original_event_id":"in",
             "corrected_at":T0.isoformat()}
        d = {"decision_id":"d1","request_id":"r1","venue_id":"v1",
             "decision":"approved","manager_id":"m1","decided_at":T0.isoformat()}
        with self.assertRaises(ProjectionIntegrityError):
            project([event("in","clock_in",0)], [a,dict(a,adjustment_id="a2",request_id="r2")], [d])

    def test_unapproved_adjustment_fails_closed(self):
        a = {"adjustment_id":"a1","request_id":"r1","decision_id":"d1",
             "venue_id":"v1","staff_id":"s1","original_event_id":"in",
             "corrected_at":T0.isoformat()}
        d = {"decision_id":"d1","request_id":"r1","venue_id":"v1",
             "decision":"rejected","manager_id":"m1","decided_at":T0.isoformat()}
        with self.assertRaises(ProjectionIntegrityError):
            project([event("in","clock_in",0)], [a], [d])

    def test_open_break_is_not_synthesized_closed(self):
        result = project([event("in","clock_in",0), event("bs","break_start",20)])
        self.assertIsNone(result["break_intervals"][0]["ended_at"])
        self.assertIsNone(result["break_intervals"][0]["duration_seconds"])
        self.assertEqual(result["attendance_state"], "on_break")

    def test_invalid_transition_is_flagged_not_repaired(self):
        result = project([event("be","break_end",0)])
        self.assertEqual(result["integrity_status"], "inconsistent")

    def test_cross_venue_source_is_rejected(self):
        foreign = dict(event("in","clock_in",0), venue_id="v2")
        with self.assertRaises(ProjectionIntegrityError):
            project([foreign])

if __name__ == "__main__":
    unittest.main()
