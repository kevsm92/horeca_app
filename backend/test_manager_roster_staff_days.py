import unittest
from types import SimpleNamespace
from manager_roster_staff_days import scheduled_staff_days

P = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
BASE = dict(venue_id='fictional-a', week_start='2026-11-23', status='draft', source='persisted_roster', shifts=[])

class Tests(unittest.TestCase):
    def test_empty_and_missing_are_distinct(self):
        self.assertEqual(scheduled_staff_days(principal=P, roster=BASE)['days'][0]['scheduled_staff'], 0)
        self.assertIsNone(scheduled_staff_days(principal=P, roster=dict(BASE, status='missing'))['days'])

    def test_cross_midnight_and_deduplicate_staff(self):
        s = dict(venue_id='fictional-a', staff_id='f1', start='2026-11-23T22:00:00+01:00', end='2026-11-24T02:00:00+01:00')
        result = scheduled_staff_days(principal=P, roster=dict(BASE, shifts=[s, dict(s)]))
        self.assertEqual([d['scheduled_staff'] for d in result['days']], [1, 1, 0, 0, 0, 0, 0])
        self.assertEqual(result['attendance'], 'not_inferred')

    def test_tenant_and_role(self):
        with self.assertRaises(ValueError):
            scheduled_staff_days(principal=P, roster=dict(BASE, venue_id='fictional-b'))
        with self.assertRaises(PermissionError):
            scheduled_staff_days(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), roster=BASE)
        with self.assertRaises(ValueError):
            scheduled_staff_days(principal=P, roster=dict(BASE, shifts=[dict(venue_id='fictional-b', staff_id='x')]))

    def test_invalid_and_dst(self):
        s = dict(venue_id='fictional-a', staff_id='f1', start='2026-11-23T09:00:00', end='2026-11-23T10:00:00')
        with self.assertRaises(ValueError):
            scheduled_staff_days(principal=P, roster=dict(BASE, shifts=[s]))
        with self.assertRaises(ValueError):
            scheduled_staff_days(principal=P, roster=dict(BASE, week_start='2026-11-24'))

if __name__ == '__main__':
    unittest.main()
