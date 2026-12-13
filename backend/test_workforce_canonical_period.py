import unittest
from datetime import date
from workforce_canonical_period import canonical_period


class CanonicalWorkforcePeriodTests(unittest.TestCase):
    def test_week_is_fixed_monday_to_monday(self):
        self.assertEqual(canonical_period(
            granularity="week", start_date=date(2026, 12, 7)
        ), {
            "period_id": "week:2026-12-07",
            "granularity": "week",
            "start_inclusive": "2026-12-07",
            "end_exclusive": "2026-12-14",
        })

    def test_month_handles_year_boundary(self):
        self.assertEqual(canonical_period(
            granularity="month", start_date=date(2026, 12, 1)
        )["end_exclusive"], "2027-01-01")

    def test_rejects_noncanonical_windows(self):
        for granularity, start in (
            ("day", date(2026, 12, 7)),
            ("week", date(2026, 12, 8)),
            ("month", date(2026, 12, 2)),
        ):
            with self.subTest(granularity=granularity, start=start):
                with self.assertRaises(ValueError):
                    canonical_period(granularity=granularity, start_date=start)

    def test_rejects_non_date(self):
        with self.assertRaises(ValueError):
            canonical_period(granularity="week", start_date="2026-12-07")


if __name__ == "__main__":
    unittest.main(verbosity=2)
