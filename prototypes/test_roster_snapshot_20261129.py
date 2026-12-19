import unittest
from roster_snapshot_20261129 import weekly_snapshot

P = {'role': 'manager', 'venue_id': 'fictional-a'}
S = [dict(id='s1', venue_id='fictional-a', staff_id='fictional-1', station='bar', starts_at='2026-11-29T23:00:00+01:00', ends_at='2026-11-30T03:00:00+01:00'), dict(id='s2', venue_id='fictional-b', staff_id='fictional-2', station='kitchen', starts_at='2026-11-30T10:00:00+01:00', ends_at='2026-11-30T18:00:00+01:00')]

class SnapshotTests(unittest.TestCase):
    def test_venue_isolation_and_unknown_attendance(self):
        result = weekly_snapshot(principal=P, venue_id='fictional-a', week_start='2026-11-23', shifts=S)
        self.assertEqual([s['id'] for s in result['shifts']], ['s1'])
        self.assertEqual(result['shifts'][0]['attendance'], 'unknown')
    def test_non_manager_denied(self):
        with self.assertRaises(PermissionError):
            weekly_snapshot(principal={'role':'staff','venue_id':'fictional-a'},venue_id='fictional-a',week_start='2026-11-23',shifts=S)
    def test_cross_venue_denied(self):
        with self.assertRaises(PermissionError):
            weekly_snapshot(principal=P,venue_id='fictional-b',week_start='2026-11-23',shifts=S)
    def test_invalid_week_rejected(self):
        with self.assertRaises(ValueError):
            weekly_snapshot(principal=P,venue_id='fictional-a',week_start='2026-11-24',shifts=S)
    def test_naive_time_rejected(self):
        bad=[dict(S[0],starts_at='2026-11-29T23:00:00')]
        with self.assertRaises(ValueError):
            weekly_snapshot(principal=P,venue_id='fictional-a',week_start='2026-11-23',shifts=bad)

if __name__ == '__main__': unittest.main()
