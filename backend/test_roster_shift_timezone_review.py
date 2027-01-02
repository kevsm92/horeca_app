import unittest
from types import SimpleNamespace
from roster_shift_timezone_review import review_timezone_transitions

P = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')

def shift(start, end, venue='fictional-a'):
    return {'id': 's1', 'venue_id': venue, 'start_at': start, 'end_at': end}

class ReviewTests(unittest.TestCase):
    def test_spring_forward_elapsed_time(self):
        result = review_timezone_transitions(principal=P, venue_timezone='Europe/Brussels', shifts=[shift('2027-03-28T01:30:00+01:00', '2027-03-28T03:30:00+02:00')])
        self.assertEqual(result['review_required'][0]['elapsed_minutes'], 60)
        self.assertFalse(result['is_attendance'])

    def test_fall_back_elapsed_time(self):
        result = review_timezone_transitions(principal=P, venue_timezone='Europe/Brussels', shifts=[shift('2027-10-31T02:30:00+02:00', '2027-10-31T02:30:00+01:00')])
        self.assertEqual(result['review_required'][0]['elapsed_minutes'], 60)

    def test_normal_shift(self):
        self.assertEqual(review_timezone_transitions(principal=P, venue_timezone='Europe/Brussels', shifts=[shift('2026-11-30T08:00:00+01:00', '2026-11-30T16:00:00+01:00')])['review_required'], [])

    def test_security_and_invalid_offset(self):
        with self.assertRaises(PermissionError):
            review_timezone_transitions(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), venue_timezone='Europe/Brussels', shifts=[])
        with self.assertRaises(ValueError):
            review_timezone_transitions(principal=P, venue_timezone='Europe/Brussels', shifts=[shift('2026-11-30T08:00:00+01:00', '2026-11-30T16:00:00+01:00', 'fictional-b')])
        with self.assertRaises(ValueError):
            review_timezone_transitions(principal=P, venue_timezone='Europe/Brussels', shifts=[shift('2027-03-28T03:30:00+01:00', '2027-03-28T04:30:00+02:00')])

if __name__ == '__main__':
    unittest.main()
