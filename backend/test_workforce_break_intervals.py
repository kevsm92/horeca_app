import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo
from workforce_break_intervals import project_break_intervals


class BreakIntervalProjectionTests(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2026, 12, 19, 1, tzinfo=timezone.utc)

    def event(self, employee, shift, kind, minutes):
        return SimpleNamespace(employee_id=employee, shift_id=shift, kind=kind,
                               occurred_at=self.base + timedelta(minutes=minutes))

    def test_completed_break_has_exact_duration_and_shift_provenance(self):
        intervals = project_break_intervals([self.event("staff-a", "shift-1", "BREAK_START", 30), self.event("staff-a", "shift-1", "BREAK_END", 45)])
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0].duration_seconds, 900)
        self.assertEqual(intervals[0].shift_id, "shift-1")

    def test_open_intervals_for_two_shifts_are_independent(self):
        intervals = project_break_intervals([self.event("staff-a", "shift-1", "BREAK_START", 10), self.event("staff-a", "shift-2", "BREAK_START", 15)])
        self.assertEqual({x.shift_id for x in intervals}, {"shift-1", "shift-2"})
        self.assertTrue(all(x.ended_at is None for x in intervals))

    def test_end_on_another_shift_is_orphan_and_does_not_close_start(self):
        with self.assertRaisesRegex(ValueError, "without start"):
            project_break_intervals([self.event("staff-a", "shift-1", "BREAK_START", 10), self.event("staff-a", "shift-2", "BREAK_END", 20)])
        remaining = project_break_intervals([self.event("staff-a", "shift-1", "BREAK_START", 10)])
        self.assertIsNone(remaining[0].ended_at)

    def test_duplicate_start_is_scoped_to_same_shift(self):
        with self.assertRaisesRegex(ValueError, "already active"):
            project_break_intervals([self.event("staff-a", "shift-1", "BREAK_START", 10), self.event("staff-a", "shift-1", "BREAK_START", 20)])
        self.assertEqual(len(project_break_intervals([self.event("staff-a", "shift-1", "BREAK_START", 10), self.event("staff-a", "shift-2", "BREAK_START", 20)])), 2)

    def test_missing_shift_id_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "shift_id required"):
            project_break_intervals([self.event("staff-a", "", "BREAK_START", 10)])

    def test_chronology_is_per_employee_and_shift(self):
        intervals = project_break_intervals([self.event("staff-a", "shift-1", "BREAK_START", 30), self.event("staff-b", "shift-1", "BREAK_START", 10), self.event("staff-a", "shift-1", "BREAK_END", 45)])
        self.assertEqual(next(x for x in intervals if x.employee_id == "staff-a").duration_seconds, 900)

    def test_naive_timestamp_and_unknown_kind_fail_closed(self):
        naive = SimpleNamespace(employee_id="staff-a", shift_id="shift-1", kind="BREAK_START", occurred_at=datetime(2026, 12, 19))
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            project_break_intervals([naive])
        with self.assertRaisesRegex(ValueError, "unsupported break event kind"):
            project_break_intervals([self.event("staff-a", "shift-1", "CLOCK_OUT", 30)])

    def test_spring_forward_duration_uses_elapsed_instants(self):
        zone = ZoneInfo("Europe/Brussels")
        start = datetime(2026, 3, 29, 1, 30, tzinfo=zone)
        end = datetime(2026, 3, 29, 3, 30, tzinfo=zone)
        result = project_break_intervals([
            SimpleNamespace(employee_id="a", shift_id="s", kind="BREAK_START", occurred_at=start),
            SimpleNamespace(employee_id="a", shift_id="s", kind="BREAK_END", occurred_at=end),
        ])[0]
        self.assertEqual(result.duration_seconds, 3600)
        self.assertEqual(result.started_at, start.astimezone(timezone.utc))

    def test_autumn_fallback_repeated_wall_time_is_ordered_by_instant(self):
        zone = ZoneInfo("Europe/Brussels")
        first = datetime(2026, 10, 25, 2, 30, fold=0, tzinfo=zone)
        second = datetime(2026, 10, 25, 2, 30, fold=1, tzinfo=zone)
        result = project_break_intervals([
            SimpleNamespace(employee_id="a", shift_id="s", kind="BREAK_START", occurred_at=first),
            SimpleNamespace(employee_id="a", shift_id="s", kind="BREAK_END", occurred_at=second),
        ])[0]
        self.assertEqual(result.duration_seconds, 3600)
        self.assertLess(result.started_at, result.ended_at)

    def test_output_timestamps_are_normalized_utc(self):
        zone = ZoneInfo("Europe/Brussels")
        result = project_break_intervals([
            SimpleNamespace(employee_id="a", shift_id="s", kind="BREAK_START",
                            occurred_at=datetime(2026, 12, 19, 10, tzinfo=zone)),
        ])[0]
        self.assertEqual(result.started_at.tzinfo, timezone.utc)


if __name__ == "__main__":
    unittest.main()
