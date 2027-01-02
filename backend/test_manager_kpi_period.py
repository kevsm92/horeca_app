import unittest
from datetime import date, datetime, timedelta, timezone
from manager_kpi_period import reporting_window


class ReportingWindowTests(unittest.TestCase):
    def test_day_uses_venue_midnight_and_half_open_range(self):
        result = reporting_window(range_name="day", anchor_date=date(2026, 12, 7), timezone_name="Europe/Brussels")
        self.assertEqual(result["period_start"], datetime(2026, 12, 6, 23, tzinfo=timezone.utc))
        self.assertEqual(result["period_end"] - result["period_start"], timedelta(days=1))

    def test_dst_spring_day_is_23_hours(self):
        result = reporting_window(range_name="day", anchor_date=date(2027, 3, 28), timezone_name="Europe/Brussels")
        self.assertEqual(result["period_end"] - result["period_start"], timedelta(hours=23))

    def test_dst_autumn_day_is_25_hours(self):
        result = reporting_window(range_name="day", anchor_date=date(2027, 10, 31), timezone_name="Europe/Brussels")
        self.assertEqual(result["period_end"] - result["period_start"], timedelta(hours=25))

    def test_week_starts_monday_and_spans_dst_correctly(self):
        result = reporting_window(range_name="week", anchor_date=date(2027, 3, 25), timezone_name="Europe/Brussels")
        self.assertEqual(result["local_start_date"], date(2027, 3, 22))
        self.assertEqual(result["local_end_date_exclusive"], date(2027, 3, 29))
        self.assertEqual(result["period_end"] - result["period_start"], timedelta(days=7) - timedelta(hours=1))

    def test_month_handles_year_rollover(self):
        result = reporting_window(range_name="month", anchor_date=date(2026, 12, 18), timezone_name="Europe/Brussels")
        self.assertEqual(result["local_start_date"], date(2026, 12, 1))
        self.assertEqual(result["local_end_date_exclusive"], date(2027, 1, 1))

    def test_rejects_bad_range_date_and_timezone(self):
        cases = [
            dict(range_name="quarter", anchor_date=date(2026, 1, 1), timezone_name="Europe/Brussels"),
            dict(range_name="day", anchor_date=datetime(2026, 1, 1, tzinfo=timezone.utc), timezone_name="Europe/Brussels"),
            dict(range_name="day", anchor_date=date(2026, 1, 1), timezone_name="Mars/Olympus"),
        ]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                reporting_window(**kwargs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
