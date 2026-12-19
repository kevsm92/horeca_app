import unittest
from datetime import date
from horeca_ops.operational_trends import project_daily_trend


class OperationalTrendTests(unittest.TestCase):
    def test_missing_days_are_not_zero_filled(self):
        points = project_daily_trend(
            daily_totals={"2026-12-11": 0, "2026-12-13": 4},
            start_day=date(2026, 12, 11), end_day=date(2026, 12, 13),
            venue_timezone="Europe/Brussels",
        )
        self.assertEqual([(p.value, p.status) for p in points],
                         [(0, "available"), (None, "unavailable"), (4, "available")])

    def test_rejects_bad_values_and_out_of_range_data(self):
        args = dict(start_day=date(2026, 12, 11), end_day=date(2026, 12, 12),
                    venue_timezone="Europe/Brussels")
        for totals in ({"2026-12-11": True}, {"2026-12-11": -1},
                       {"2026-12-13": 1}):
            with self.subTest(totals=totals), self.assertRaises(ValueError):
                project_daily_trend(daily_totals=totals, **args)

    def test_rejects_invalid_range_and_timezone(self):
        with self.assertRaises(ValueError):
            project_daily_trend(daily_totals={}, start_day=date(2026, 12, 13),
                                end_day=date(2026, 12, 11), venue_timezone="Europe/Brussels")
        with self.assertRaises(ValueError):
            project_daily_trend(daily_totals={}, start_day=date(2026, 12, 11),
                                end_day=date(2026, 12, 11), venue_timezone="Mars/Olympus")

    def test_range_is_bounded(self):
        with self.assertRaises(ValueError):
            project_daily_trend(daily_totals={}, start_day=date(2026, 1, 1),
                                end_day=date(2026, 4, 5), venue_timezone="UTC")


if __name__ == "__main__":
    unittest.main()
