import unittest
from datetime import datetime, timezone
from workforce_rules.availability_time import (
    LocalTimeResolutionError, resolve_unambiguous_local_time,
)


class AvailabilityLocalTimeTests(unittest.TestCase):
    def test_normal_brussels_wall_time_resolves_to_utc(self):
        actual = resolve_unambiguous_local_time(
            datetime(2026, 2, 10, 9, 30), "Europe/Brussels")
        self.assertEqual(actual, datetime(2026, 2, 10, 8, 30, tzinfo=timezone.utc))

    def test_dst_gap_is_rejected(self):
        with self.assertRaisesRegex(LocalTimeResolutionError, "nonexistent"):
            resolve_unambiguous_local_time(
                datetime(2026, 3, 29, 2, 30), "Europe/Brussels")

    def test_dst_fold_is_rejected(self):
        with self.assertRaisesRegex(LocalTimeResolutionError, "ambiguous"):
            resolve_unambiguous_local_time(
                datetime(2026, 10, 25, 2, 30), "Europe/Brussels")

    def test_already_aware_input_is_rejected(self):
        with self.assertRaisesRegex(LocalTimeResolutionError, "naive"):
            resolve_unambiguous_local_time(
                datetime(2026, 2, 10, 9, 30, tzinfo=timezone.utc), "Europe/Brussels")

    def test_unknown_zone_is_rejected(self):
        with self.assertRaisesRegex(LocalTimeResolutionError, "unknown"):
            resolve_unambiguous_local_time(datetime(2026, 2, 10, 9, 30), "Mars/Olympus")

    def test_missing_zone_is_rejected(self):
        with self.assertRaisesRegex(LocalTimeResolutionError, "required"):
            resolve_unambiguous_local_time(datetime(2026, 2, 10, 9, 30), "")


if __name__ == "__main__":
    unittest.main()
