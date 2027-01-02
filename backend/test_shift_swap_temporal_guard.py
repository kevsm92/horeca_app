"""Regression tests for the shift-swap apply-time temporal guard."""
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from employee_shift_swap_apply_store import _shift_has_started


class ShiftSwapTemporalGuardTests(unittest.TestCase):
    def test_future_shift_is_still_eligible(self):
        start = datetime(2026, 12, 30, 15, tzinfo=timezone.utc)
        applied = datetime(2026, 12, 30, 14, 59, 59, tzinfo=timezone.utc)
        self.assertFalse(_shift_has_started(start, applied))

    def test_exact_start_instant_is_already_started(self):
        start = datetime(2026, 12, 30, 15, tzinfo=timezone.utc)
        self.assertTrue(_shift_has_started(start, start))

    def test_past_start_instant_is_already_started(self):
        start = datetime(2026, 12, 30, 15, tzinfo=timezone.utc)
        applied = datetime(2026, 12, 30, 15, 0, 1, tzinfo=timezone.utc)
        self.assertTrue(_shift_has_started(start, applied))

    def test_equivalent_instants_with_different_offsets_match(self):
        start = datetime.fromisoformat("2026-12-30T16:00:00+01:00")
        applied = datetime.fromisoformat("2026-12-30T15:00:00+00:00")
        self.assertTrue(_shift_has_started(start, applied))

    def test_dst_fall_back_fold_compares_instants_not_wall_clock(self):
        brussels = ZoneInfo("Europe/Brussels")
        first_0230 = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=0)
        second_0230 = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=1)
        self.assertFalse(_shift_has_started(second_0230, first_0230))
        self.assertTrue(_shift_has_started(first_0230, second_0230))


if __name__ == "__main__":
    unittest.main()
