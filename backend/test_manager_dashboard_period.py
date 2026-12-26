import unittest
from datetime import date
from types import SimpleNamespace
from manager_dashboard_period import reporting_window

class WindowTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
    def window(self, day, period='day', **kw):
        return reporting_window(principal=kw.get('principal', self.manager), local_date=day,
                                period=period, venue_timezone=kw.get('tz', 'Europe/Brussels'))
    def test_spring_dst_day_is_23_hours(self):
        w = self.window(date(2027, 3, 28))
        self.assertEqual(w['start_utc'], '2027-03-27T23:00:00+00:00')
        self.assertEqual(w['end_utc_exclusive'], '2027-03-28T22:00:00+00:00')
    def test_autumn_dst_day_is_25_hours(self):
        w = self.window(date(2027, 10, 31))
        self.assertEqual(w['start_utc'], '2027-10-30T22:00:00+00:00')
        self.assertEqual(w['end_utc_exclusive'], '2027-10-31T23:00:00+00:00')
    def test_week_monday_and_month_rollover(self):
        self.assertEqual(self.window(date(2026, 11, 29), 'week')['local_start'], '2026-11-23')
        self.assertEqual(self.window(date(2026, 12, 30), 'month')['local_end_exclusive'], '2027-01-01')
    def test_denied_and_bad_input(self):
        with self.assertRaises(PermissionError):
            self.window(date(2026, 11, 29), principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'))
        for kw in ({'tz':'Mars/Phobos'}, {'period':'year'}):
            with self.assertRaises(ValueError):
                reporting_window(principal=self.manager, local_date=date(2026, 11, 29),
                                 period=kw.get('period','day'), venue_timezone=kw.get('tz','Europe/Brussels'))
    def test_venue_provenance_and_no_fake_metrics(self):
        w = self.window(date(2026, 11, 29))
        self.assertEqual(w['venue_id'], 'fictional-a')
        self.assertEqual(w['metrics'], 'not_loaded')

if __name__ == '__main__':
    unittest.main()
