import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from workforce_break_intervals import project_break_intervals

class BreakIntervalProjectionTests(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2026, 12, 11, 1, tzinfo=timezone.utc)

    def event(self, employee, kind, minutes):
        return SimpleNamespace(employee_id=employee, kind=kind,
                               occurred_at=self.base + timedelta(minutes=minutes))

    def test_completed_break_has_exact_duration(self):
        intervals = project_break_intervals([
            self.event("staff-a", "BREAK_START", 30),
            self.event("staff-a", "BREAK_END", 45),
        ])
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0].duration_seconds, 900)

    def test_unmatched_start_is_visible_not_assumed_complete(self):
        intervals = project_break_intervals([self.event("staff-a", "BREAK_START", 30)])
        self.assertIsNone(intervals[0].ended_at)
        self.assertIsNone(intervals[0].duration_seconds)

    def test_multiple_employees_are_paired_independently(self):
        intervals = project_break_intervals([
            self.event("staff-a", "BREAK_START", 10),
            self.event("staff-b", "BREAK_START", 15),
            self.event("staff-a", "BREAK_END", 25),
            self.event("staff-b", "BREAK_END", 35),
        ])
        self.assertEqual([x.duration_seconds for x in intervals], [900, 1200])

    def test_duplicate_start_and_orphan_end_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "already active"):
            project_break_intervals([
                self.event("staff-a", "BREAK_START", 10),
                self.event("staff-a", "BREAK_START", 20),
            ])
        with self.assertRaisesRegex(ValueError, "without start"):
            project_break_intervals([self.event("staff-a", "BREAK_END", 10)])

    def test_naive_or_non_chronological_events_rejected(self):
        naive = SimpleNamespace(employee_id="staff-a", kind="BREAK_START",
                                occurred_at=datetime(2026, 12, 11))
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            project_break_intervals([naive])
        with self.assertRaisesRegex(ValueError, "strictly chronological"):
            project_break_intervals([
                self.event("staff-a", "BREAK_START", 20),
                self.event("staff-a", "BREAK_END", 10),
            ])

    def test_unknown_event_kind_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unsupported break event kind"):
            project_break_intervals([self.event("staff-a", "CLOCK_OUT", 30)])

if __name__ == "__main__":
    unittest.main()
