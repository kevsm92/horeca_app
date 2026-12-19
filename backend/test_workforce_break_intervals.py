import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from workforce_break_intervals import project_break_intervals


class BreakIntervalProjectionTests(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2026, 12, 11, 1, tzinfo=timezone.utc)

    def event(self, employee, shift, kind, minutes):
        return SimpleNamespace(
            employee_id=employee, shift_id=shift, kind=kind,
            occurred_at=self.base + timedelta(minutes=minutes),
        )

    def test_completed_break_has_exact_duration_and_shift(self):
        intervals = project_break_intervals([
            self.event("staff-a", "shift-1", "BREAK_START", 30),
            self.event("staff-a", "shift-1", "BREAK_END", 45),
        ])
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0].shift_id, "shift-1")
        self.assertEqual(intervals[0].duration_seconds, 900)

    def test_unmatched_start_is_visible_not_assumed_complete(self):
        intervals = project_break_intervals([
            self.event("staff-a", "shift-1", "BREAK_START", 30)
        ])
        self.assertIsNone(intervals[0].ended_at)
        self.assertIsNone(intervals[0].duration_seconds)

    def test_same_employee_shifts_are_paired_independently(self):
        intervals = project_break_intervals([
            self.event("staff-a", "shift-1", "BREAK_START", 10),
            self.event("staff-a", "shift-2", "BREAK_START", 15),
            self.event("staff-a", "shift-1", "BREAK_END", 25),
            self.event("staff-a", "shift-2", "BREAK_END", 35),
        ])
        self.assertEqual(
            {(x.shift_id, x.duration_seconds) for x in intervals},
            {("shift-1", 900), ("shift-2", 1200)},
        )

    def test_end_on_another_shift_is_orphan_even_with_active_start(self):
        with self.assertRaisesRegex(ValueError, "without start for shift"):
            project_break_intervals([
                self.event("staff-a", "shift-1", "BREAK_START", 10),
                self.event("staff-a", "shift-2", "BREAK_END", 20),
            ])

    def test_duplicate_start_is_scoped_to_same_shift(self):
        with self.assertRaisesRegex(ValueError, "already active"):
            project_break_intervals([
                self.event("staff-a", "shift-1", "BREAK_START", 10),
                self.event("staff-a", "shift-1", "BREAK_START", 20),
            ])
        intervals = project_break_intervals([
            self.event("staff-a", "shift-1", "BREAK_START", 10),
            self.event("staff-a", "shift-2", "BREAK_START", 20),
        ])
        self.assertEqual({x.shift_id for x in intervals}, {"shift-1", "shift-2"})

    def test_missing_shift_id_fails_closed(self):
        event = SimpleNamespace(
            employee_id="staff-a", kind="BREAK_START",
            occurred_at=self.base,
        )
        with self.assertRaisesRegex(ValueError, "shift_id required"):
            project_break_intervals([event])

    def test_naive_or_non_chronological_events_rejected_per_pair(self):
        naive = SimpleNamespace(
            employee_id="staff-a", shift_id="shift-1",
            kind="BREAK_START", occurred_at=datetime(2026, 12, 11),
        )
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            project_break_intervals([naive])
        with self.assertRaisesRegex(ValueError, "strictly chronological"):
            project_break_intervals([
                self.event("staff-a", "shift-1", "BREAK_START", 20),
                self.event("staff-a", "shift-1", "BREAK_END", 10),
            ])

    def test_unknown_event_kind_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unsupported break event kind"):
            project_break_intervals([
                self.event("staff-a", "shift-1", "CLOCK_OUT", 30)
            ])


if __name__ == "__main__":
    unittest.main()
