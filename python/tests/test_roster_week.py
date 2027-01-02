import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from roster_week import weekly_roster

TZ = ZoneInfo('Europe/Brussels')


def shift(id, venue='a', start=None, end=None):
    return dict(id=id, venue_id=venue, staff_id='fictional-1', station_id='bar',
                starts_at=start or datetime(2026, 11, 30, 9, tzinfo=TZ),
                ends_at=end or datetime(2026, 11, 30, 17, tzinfo=TZ))


class RosterWeekTests(unittest.TestCase):
    def test_tenant_isolation_and_no_presence_inference(self):
        result = weekly_roster([shift('a'), shift('b', 'other')], venue_id='a', week_start=date(2026, 11, 30))
        self.assertEqual([s['id'] for s in result['shifts']], ['a'])
        self.assertEqual(result['attendance'], 'unavailable')
        self.assertEqual(result['shifts'][0]['status'], 'scheduled')

    def test_cross_midnight_overlap_previous_week(self):
        result = weekly_roster([shift('night', start=datetime(2026, 11, 29, 23, tzinfo=TZ), end=datetime(2026, 11, 30, 2, tzinfo=TZ))], venue_id='a', week_start=date(2026, 11, 30))
        self.assertEqual(len(result['shifts']), 1)

    def test_dst_week_boundary(self):
        result = weekly_roster([shift('dst', start=datetime(2027, 3, 28, 23, tzinfo=TZ), end=datetime(2027, 3, 29, 2, tzinfo=TZ))], venue_id='a', week_start=date(2027, 3, 29))
        self.assertEqual(len(result['shifts']), 1)

    def test_reject_naive_and_reverse(self):
        with self.assertRaises(ValueError):
            weekly_roster([shift('x', start=datetime(2026, 11, 30, 9))], venue_id='a', week_start=date(2026, 11, 30))
        with self.assertRaises(ValueError):
            weekly_roster([shift('x', start=datetime(2026, 11, 30, 18, tzinfo=TZ))], venue_id='a', week_start=date(2026, 11, 30))

    def test_reject_duplicate_and_non_monday(self):
        with self.assertRaises(ValueError):
            weekly_roster([shift('x'), shift('x')], venue_id='a', week_start=date(2026, 11, 30))
        with self.assertRaises(ValueError):
            weekly_roster([], venue_id='a', week_start=date(2026, 12, 1))


if __name__ == '__main__':
    unittest.main()
