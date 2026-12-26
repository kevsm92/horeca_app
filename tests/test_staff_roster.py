import unittest
from datetime import date, datetime, timezone

from staff_roster import Shift, StaffMember, weekly_roster


class RosterTests(unittest.TestCase):
    def setUp(self):
        tz = timezone.utc
        self.staff = [
            StaffMember("s1", "v1", "Alex"),
            StaffMember("s2", "v1", "Bo"),
        ]
        self.shifts = [
            Shift(
                "sh1",
                "s1",
                "v1",
                "server",
                "floor",
                datetime(2026, 12, 7, 10, tzinfo=tz),
                datetime(2026, 12, 7, 18, tzinfo=tz),
            ),
            Shift(
                "sh2",
                "s1",
                "v1",
                "server",
                "bar",
                datetime(2026, 12, 7, 20, tzinfo=tz),
                datetime(2026, 12, 8, 2, tzinfo=tz),
            ),
        ]

    def test_monday_sunday_and_off_state(self):
        days = weekly_roster(
            venue_id="v1",
            week=date(2026, 12, 7),
            staff=self.staff,
            shifts=self.shifts,
        )
        self.assertEqual(days[0][0], date(2026, 12, 7))
        self.assertEqual(days[-1][0], date(2026, 12, 13))
        self.assertEqual(
            [row.shift_id for row in days[0][1] if row.shift_id],
            ["sh1", "sh2"],
        )
        self.assertEqual(days[0][1][0].role, "server")
        self.assertIsNone(days[1][1][1].shift_id)

    def test_cross_venue_is_rejected(self):
        bad_shift = Shift(
            "x",
            "s1",
            "v2",
            "server",
            "floor",
            datetime(2026, 12, 7, 10, tzinfo=timezone.utc),
            datetime(2026, 12, 7, 12, tzinfo=timezone.utc),
        )
        with self.assertRaises(PermissionError):
            weekly_roster(
                venue_id="v1",
                week=date(2026, 12, 7),
                staff=self.staff,
                shifts=[bad_shift],
            )

    def test_unknown_staff_and_bad_times_rejected(self):
        unknown = Shift(
            "x",
            "s9",
            "v1",
            "server",
            "floor",
            datetime(2026, 12, 7, 10, tzinfo=timezone.utc),
            datetime(2026, 12, 7, 12, tzinfo=timezone.utc),
        )
        with self.assertRaises(ValueError):
            weekly_roster(
                venue_id="v1",
                week=date(2026, 12, 7),
                staff=self.staff,
                shifts=[unknown],
            )

        naive = Shift(
            "x",
            "s1",
            "v1",
            "server",
            "floor",
            datetime(2026, 12, 7, 12),
            datetime(2026, 12, 7, 13, tzinfo=timezone.utc),
        )
        with self.assertRaises(ValueError):
            weekly_roster(
                venue_id="v1",
                week=date(2026, 12, 7),
                staff=self.staff,
                shifts=[naive],
            )


if __name__ == "__main__":
    unittest.main()
