import unittest

from staff_availability_conflicts import find_availability_shift_overlaps


class AvailabilityConflictTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "venue_id": "venue-a", "staff_id": "staff-a",
            "starts_at": "2026-12-18T10:00:00+01:00",
            "ends_at": "2026-12-18T14:00:00+01:00",
        }
        self.shift = {
            "venue_id": "venue-a", "staff_id": "staff-a", "shift_id": "shift-1",
            "starts_at": "2026-12-18T12:00:00+01:00",
            "ends_at": "2026-12-18T16:00:00+01:00", "status": "published",
        }

    def test_partial_overlap_returns_only_intersection(self):
        result = find_availability_shift_overlaps(
            request=self.request, shifts=[self.shift])
        self.assertTrue(result["has_conflicts"])
        self.assertEqual(result["decision"], "human_review_required")
        self.assertEqual(result["conflicts"], [{
            "shift_id": "shift-1",
            "overlap_starts_at": "2026-12-18T11:00:00+00:00",
            "overlap_ends_at": "2026-12-18T13:00:00+00:00",
        }])

    def test_adjacent_half_open_intervals_do_not_overlap(self):
        adjacent = dict(self.shift, starts_at="2026-12-18T14:00:00+01:00",
                        ends_at="2026-12-18T16:00:00+01:00")
        result = find_availability_shift_overlaps(
            request=self.request, shifts=[adjacent])
        self.assertFalse(result["has_conflicts"])
        self.assertEqual(result["decision"], "no_overlap_found")

    def test_other_venue_and_other_employee_are_isolated(self):
        foreign = dict(self.shift, venue_id="venue-b", shift_id="foreign")
        colleague = dict(self.shift, staff_id="staff-b", shift_id="colleague")
        result = find_availability_shift_overlaps(
            request=self.request, shifts=[foreign, colleague])
        self.assertEqual(result["conflicts"], [])

    def test_cancelled_shift_is_ignored(self):
        cancelled = dict(self.shift, status="cancelled")
        self.assertEqual(find_availability_shift_overlaps(
            request=self.request, shifts=[cancelled])["conflicts"], [])

    def test_invalid_or_naive_interval_fails_closed(self):
        with self.assertRaises(ValueError):
            find_availability_shift_overlaps(
                request=dict(self.request, ends_at="2026-12-18T09:00:00"),
                shifts=[])
        bad = dict(self.shift, starts_at="2026-12-18T12:00:00")
        with self.assertRaisesRegex(ValueError, "timezone"):
            find_availability_shift_overlaps(
                request=self.request, shifts=[bad])

    def test_non_positive_shift_fails_closed(self):
        bad = dict(self.shift, starts_at="2026-12-18T16:00:00+01:00",
                   ends_at="2026-12-18T12:00:00+01:00")
        with self.assertRaisesRegex(ValueError, "positive"):
            find_availability_shift_overlaps(
                request=self.request, shifts=[bad])


if __name__ == "__main__":
    unittest.main()
