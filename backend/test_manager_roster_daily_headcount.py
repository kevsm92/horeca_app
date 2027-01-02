import unittest
from datetime import date, datetime, timezone
from manager_roster_daily_headcount import daily_scheduled_headcount


class DailyHeadcountTests(unittest.TestCase):
    def test_midnight_and_duplicate_staff_not_double_counted(self):
        shifts = [
            dict(id='a', venue_id='v1', staff_id='fictional-a', starts_at=datetime(2026, 11, 30, 22, tzinfo=timezone.utc), ends_at=datetime(2026, 12, 1, 2, tzinfo=timezone.utc)),
            dict(id='b', venue_id='v1', staff_id='fictional-a', starts_at=datetime(2026, 12, 1, 12, tzinfo=timezone.utc), ends_at=datetime(2026, 12, 1, 14, tzinfo=timezone.utc)),
            dict(id='other', venue_id='v2', staff_id='fictional-b', starts_at=datetime(2026, 12, 1, 12, tzinfo=timezone.utc), ends_at=datetime(2026, 12, 1, 14, tzinfo=timezone.utc)),
        ]
        result = daily_scheduled_headcount(shifts, venue_id='v1', monday=date(2026, 11, 30))
        self.assertEqual([d['scheduled_unique_staff'] for d in result['days']], [1, 1, 0, 0, 0, 0, 0])
        self.assertEqual(result['attendance'], 'not_measured')

    def test_dst_spring_forward_day(self):
        shift = dict(id='dst', venue_id='v', staff_id='fictional', starts_at=datetime(2027, 3, 28, 0, 30, tzinfo=timezone.utc), ends_at=datetime(2027, 3, 28, 1, 30, tzinfo=timezone.utc))
        result = daily_scheduled_headcount([shift], venue_id='v', monday=date(2027, 3, 22))
        self.assertEqual(result['days'][6]['scheduled_unique_staff'], 1)

    def test_reject_invalid_and_duplicate_shift_ids(self):
        shift = dict(id='a', venue_id='v', staff_id='fictional', starts_at=datetime(2026, 12, 1, 12, tzinfo=timezone.utc), ends_at=datetime(2026, 12, 1, 14, tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            daily_scheduled_headcount([shift, shift], venue_id='v', monday=date(2026, 11, 30))
        with self.assertRaises(ValueError):
            daily_scheduled_headcount([shift], venue_id='v', monday=date(2026, 12, 1))
        with self.assertRaises(ValueError):
            daily_scheduled_headcount([dict(shift, ends_at=shift['starts_at'])], venue_id='v', monday=date(2026, 11, 30))


if __name__ == '__main__':
    unittest.main()
