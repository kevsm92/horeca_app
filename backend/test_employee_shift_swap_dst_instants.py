import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from backend.employee_shift_swap_apply_store import _shift_has_started


class ShiftSwapDstInstantTests(unittest.TestCase):
    def test_repeated_brussels_wall_time_is_compared_as_distinct_instants(self):
        brussels = ZoneInfo("Europe/Brussels")
        first_0230 = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=0)
        second_0230 = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=1)

        self.assertNotEqual(first_0230.astimezone(ZoneInfo("UTC")),
                            second_0230.astimezone(ZoneInfo("UTC")))
        self.assertFalse(_shift_has_started(second_0230, first_0230))
        self.assertTrue(_shift_has_started(first_0230, second_0230))
        self.assertTrue(_shift_has_started(second_0230, second_0230))

    def test_equivalent_instants_with_different_offsets_are_equal_for_guard(self):
        shift_start = datetime.fromisoformat("2026-10-25T02:30:00+02:00")
        applied_at = datetime.fromisoformat("2026-10-25T01:30:00+01:00")
        self.assertTrue(_shift_has_started(shift_start, applied_at))

    def test_strictly_before_shift_start_remains_eligible(self):
        shift_start = datetime.fromisoformat("2026-10-25T02:30:00+01:00")
        applied_at = datetime.fromisoformat("2026-10-25T02:29:59+01:00")
        self.assertFalse(_shift_has_started(shift_start, applied_at))


if __name__ == "__main__":
    unittest.main()
