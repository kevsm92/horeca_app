import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from roster_long_shift_review import long_shift_review


class LongShiftReviewTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role='manager', venue_id='v1')
        self.start = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)

    def shift(self, sid, minutes, venue='v1'):
        return {'id': sid, 'venue_id': venue, 'start_utc': self.start,
                'end_utc': self.start + timedelta(minutes=minutes)}

    def test_threshold_and_tenant_filter(self):
        result = long_shift_review(principal=self.manager, shifts=[self.shift('a', 600), self.shift('b', 601), self.shift('x', 800, 'v2')])
        self.assertEqual([x['shift_id'] for x in result['alerts']], ['b'])
        self.assertEqual(result['attendance'], 'unknown')
        self.assertEqual(result['legal_compliance'], 'not_assessed')

    def test_denies_non_manager(self):
        with self.assertRaises(PermissionError):
            long_shift_review(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='v1'), shifts=[])

    def test_rejects_bad_input(self):
        for shifts, threshold in [([self.shift('a', 0)], 600), ([self.shift('a', 1)] * 2, 600), ([], True)]:
            with self.subTest(shifts=shifts, threshold=threshold), self.assertRaises(ValueError):
                long_shift_review(principal=self.manager, shifts=shifts, threshold_minutes=threshold)


if __name__ == '__main__':
    unittest.main()
