"""Synthetic shift-conflict regression tests: python -m unittest discover -s backend/tests."""
import unittest
from roster_shift_conflicts import overlapping_shift_ids

BASE = dict(venue_id="fictional-venue-a", staff_id="fictional-staff-a", start_at="2026-11-29T22:00:00+01:00", end_at="2026-11-30T02:00:00+01:00")


class RosterShiftConflictTests(unittest.TestCase):
    def test_overnight_overlap(self):
        other = dict(BASE, id="shift-1", start_at="2026-11-30T00:00:00+01:00", end_at="2026-11-30T03:00:00+01:00")
        self.assertEqual(overlapping_shift_ids(BASE, [other]), ["shift-1"])

    def test_adjacent_not_overlap(self):
        other = dict(BASE, id="shift-1", start_at=BASE["end_at"], end_at="2026-11-30T05:00:00+01:00")
        self.assertEqual(overlapping_shift_ids(BASE, [other]), [])

    def test_other_staff(self):
        self.assertEqual(overlapping_shift_ids(BASE, [dict(BASE, id="shift-2", staff_id="fictional-staff-b")]), [])

    def test_cross_venue_rejected(self):
        with self.assertRaisesRegex(ValueError, "cross-venue"):
            overlapping_shift_ids(BASE, [dict(BASE, id="shift-3", venue_id="fictional-venue-b")])

    def test_naive_timestamp_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            overlapping_shift_ids(dict(BASE, start_at="2026-11-29T22:00:00"), [])

    def test_zero_duration_rejected(self):
        with self.assertRaisesRegex(ValueError, "duration"):
            overlapping_shift_ids(dict(BASE, end_at=BASE["start_at"]), [])

    def test_same_shift_update(self):
        self.assertEqual(overlapping_shift_ids(dict(BASE, id="shift-4"), [dict(BASE, id="shift-4")]), [])

    def test_equivalent_timezone_overlap(self):
        other = dict(BASE, id="shift-5", start_at="2026-11-29T22:30:00Z", end_at="2026-11-29T23:30:00Z")
        self.assertEqual(overlapping_shift_ids(BASE, [other]), ["shift-5"])
