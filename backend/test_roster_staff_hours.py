import unittest
from types import SimpleNamespace
from roster_staff_hours import scheduled_hours_by_staff

class Tests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.snapshot = {'venue_id': 'fictional-a', 'shifts': [
            {'id': 's1', 'venue_id': 'fictional-a', 'staff_id': 'fictional-worker',
             'start_utc': '2026-11-29T22:00:00+01:00', 'end_utc': '2026-11-30T02:00:00+01:00'}]}

    def test_overnight_is_scheduled_not_presence(self):
        result = scheduled_hours_by_staff(principal=self.manager, snapshot=self.snapshot)
        self.assertEqual(result['staff'], [{'staff_id': 'fictional-worker', 'scheduled_minutes': 240}])
        self.assertFalse(result['attendance_verified'])
        self.assertFalse(result['payroll_ready'])

    def test_access_and_venue(self):
        for principal in (SimpleNamespace(authenticated=False, role='manager', venue_id='fictional-a'),
                          SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'),
                          SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-b')):
            with self.assertRaises(PermissionError):
                scheduled_hours_by_staff(principal=principal, snapshot=self.snapshot)

    def test_invalid_and_duplicate(self):
        for shifts in ([dict(self.snapshot['shifts'][0], venue_id='fictional-b')],
                       self.snapshot['shifts'] * 2,
                       [dict(self.snapshot['shifts'][0], end_utc='2026-11-29T21:00:00+01:00')],
                       [dict(self.snapshot['shifts'][0], start_utc='2026-11-29T22:00:00')]):
            with self.assertRaises(ValueError):
                scheduled_hours_by_staff(principal=self.manager, snapshot=dict(self.snapshot, shifts=shifts))

if __name__ == '__main__':
    unittest.main()
