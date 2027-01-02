import unittest
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from roster_revision import Shift, RosterConflict, propose_revision

BASE = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)

def shift(start, end, staff='fictional-1'):
    return Shift(staff, BASE + timedelta(hours=start), BASE + timedelta(hours=end), 'kitchen')

class RosterRevisionTests(unittest.TestCase):
    def propose(self, shifts=(), current=0, expected=0, venue='demo-a'):
        return propose_revision(current_revision=current, expected_revision=expected,
            current_venue='demo-a', requested_venue=venue, shifts=shifts)

    def test_adjacent(self):
        self.assertEqual(self.propose((shift(0, 4), shift(4, 8)), 3, 3), 4)
    def test_overlap(self):
        with self.assertRaises(RosterConflict):
            self.propose((shift(0, 4), shift(3, 5)))
    def test_different_staff(self):
        self.assertEqual(self.propose((shift(0, 4), shift(0, 4, 'fictional-2'))), 1)
    def test_stale(self):
        with self.assertRaises(RosterConflict):
            self.propose(current=2, expected=1)
    def test_cross_venue(self):
        with self.assertRaises(PermissionError):
            self.propose(venue='demo-b')
    def test_naive(self):
        with self.assertRaises(ValueError):
            self.propose((Shift('fictional-1', BASE.replace(tzinfo=None), BASE, 'bar'),))
    def test_reverse(self):
        with self.assertRaises(ValueError):
            self.propose((shift(4, 2),))
    def test_cross_midnight(self):
        self.assertEqual(self.propose((shift(13, 19),)), 1)

class CrossTimezoneOverlapTests(unittest.TestCase):
    def validate(self, shifts):
        return propose_revision(current_revision=0, expected_revision=0, current_venue='demo-a',
                                requested_venue='demo-a', shifts=shifts)

    def test_overlap_is_detected_across_different_utc_offsets(self):
        plus_two = timezone(timedelta(hours=2))
        plus_one = timezone(timedelta(hours=1))
        shifts = (
            Shift('fictional-1', datetime(2026, 12, 23, 12, tzinfo=plus_two), datetime(2026, 12, 23, 14, tzinfo=plus_two), 'bar'),
            Shift('fictional-1', datetime(2026, 12, 23, 11, 30, tzinfo=plus_one), datetime(2026, 12, 23, 12, 30, tzinfo=plus_one), 'kitchen'),
        )
        with self.assertRaises(RosterConflict):
            self.validate(shifts)

    def test_adjacent_shifts_across_different_utc_offsets_are_allowed(self):
        plus_two = timezone(timedelta(hours=2))
        plus_one = timezone(timedelta(hours=1))
        shifts = (
            Shift('fictional-1', datetime(2026, 12, 23, 12, tzinfo=plus_two), datetime(2026, 12, 23, 13, tzinfo=plus_two), 'bar'),
            Shift('fictional-1', datetime(2026, 12, 23, 12, tzinfo=plus_one), datetime(2026, 12, 23, 13, tzinfo=plus_one), 'kitchen'),
        )
        self.validate(shifts)

    def test_valid_shift_crossing_dst_fall_back_is_accepted(self):
        brussels = ZoneInfo('Europe/Brussels')
        valid = Shift('fictional-1', datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=0),
                      datetime(2026, 10, 25, 2, 15, tzinfo=brussels, fold=1), 'bar')
        self.assertEqual(self.validate((valid,)), 1)

    def test_dst_fall_back_overlap_uses_absolute_instants(self):
        brussels = ZoneInfo('Europe/Brussels')
        first = Shift('fictional-1', datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=0),
                      datetime(2026, 10, 25, 2, 15, tzinfo=brussels, fold=1), 'bar')
        second = Shift('fictional-1', datetime(2026, 10, 25, 2, 45, tzinfo=brussels, fold=0),
                       datetime(2026, 10, 25, 3, 15, tzinfo=brussels), 'kitchen')
        with self.assertRaises(RosterConflict):
            self.validate((first, second))

if __name__ == '__main__':
    unittest.main()
