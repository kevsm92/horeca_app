from datetime import datetime, timezone, timedelta
import unittest

from horeca_ops.attendance import AttendanceEvent, project_attendance


class AttendanceProjectionTests(unittest.TestCase):
    def setUp(self):
        self.t0 = datetime(2026, 12, 10, 7, tzinfo=timezone.utc)

    def event(self, event_id, kind, minute, venue="v1", employee="e1"):
        return AttendanceEvent(
            event_id, venue, employee, kind,
            self.t0 + timedelta(minutes=minute),
        )

    def test_clock_in_break_and_clock_out_transitions(self):
        result = project_attendance(venue_id="v1", events=[
            self.event("1", "CLOCK_IN", 0),
            self.event("2", "BREAK_START", 60),
            self.event("3", "BREAK_END", 75),
            self.event("4", "CLOCK_OUT", 120),
        ])
        self.assertEqual(result["e1"].status, "CLOCKED_OUT")
        self.assertEqual(result["e1"].last_event_at, self.t0 + timedelta(minutes=120))

    def test_schedule_is_not_an_attendance_event(self):
        self.assertEqual(project_attendance(venue_id="v1", events=[]), {})

    def test_duplicate_event_id_is_rejected(self):
        event = self.event("same", "CLOCK_IN", 0)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            project_attendance(venue_id="v1", events=[event, event])

    def test_cross_venue_event_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cross-venue"):
            project_attendance(venue_id="v1", events=[
                self.event("1", "CLOCK_IN", 0, venue="v2")
            ])

    def test_invalid_transition_and_naive_time_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid transition"):
            project_attendance(venue_id="v1", events=[
                self.event("1", "BREAK_START", 0)
            ])
        naive = AttendanceEvent("2", "v1", "e1", "CLOCK_IN", datetime(2026, 12, 10))
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            project_attendance(venue_id="v1", events=[naive])

    def test_non_chronological_employee_events_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "strictly chronological"):
            project_attendance(venue_id="v1", events=[
                self.event("1", "CLOCK_IN", 10),
                self.event("2", "CLOCK_OUT", 5),
            ])


if __name__ == "__main__":
    unittest.main()
