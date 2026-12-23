import unittest
from datetime import datetime, timezone, timedelta
from backend.roster_availability_constraints import availability_conflicts


class AvailabilityConstraintTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 12, 23, 10, tzinfo=timezone.utc)
        self.shift = {"shift_id": "shift-1", "venue_id": "venue-a",
                      "staff_id": "staff-1", "starts_at": self.start,
                      "ends_at": self.start + timedelta(hours=4)}
        self.request = {"request_id": "request-1", "venue_id": "venue-a",
                        "staff_id": "staff-1", "kind": "unavailable",
                        "status": "accepted", "starts_at": self.start + timedelta(hours=1),
                        "ends_at": self.start + timedelta(hours=2)}

    def evaluate(self, shifts=None, requests=None):
        return availability_conflicts(venue_id="venue-a",
            shifts=[self.shift] if shifts is None else shifts,
            requests=[self.request] if requests is None else requests)

    def test_accepted_unavailability_blocks_overlapping_shift(self):
        result = self.evaluate()
        self.assertEqual(len(result["blockers"]), 1)
        self.assertEqual(result["warnings"], [])

    def test_pending_unavailability_is_warning_not_hard_block(self):
        result = self.evaluate(requests=[dict(self.request, status="pending")])
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["warnings"][0]["reason"], "pending_unavailability")

    def test_declined_withdrawn_and_preferred_do_not_block(self):
        for changes in ({"status": "declined"}, {"status": "withdrawn"},
                        {"kind": "preferred"}):
            with self.subTest(changes=changes):
                self.assertEqual(self.evaluate(requests=[dict(self.request, **changes)])["blockers"], [])

    def test_other_venue_records_are_ignored(self):
        result = self.evaluate(shifts=[dict(self.shift, venue_id="venue-b")],
                               requests=[dict(self.request, venue_id="venue-b")])
        self.assertEqual(result["blockers"], [])

    def test_adjacent_interval_does_not_conflict(self):
        shift = dict(self.shift, starts_at=self.start + timedelta(hours=2),
                     ends_at=self.start + timedelta(hours=3))
        self.assertEqual(self.evaluate(shifts=[shift])["blockers"], [])

    def test_naive_or_nonpositive_intervals_fail_closed(self):
        with self.assertRaises(ValueError):
            self.evaluate(shifts=[dict(self.shift, starts_at=datetime(2026, 12, 23, 10))])
        with self.assertRaises(ValueError):
            self.evaluate(requests=[dict(self.request, ends_at=self.start)])

    def test_duplicate_shift_ids_rejected(self):
        with self.assertRaises(ValueError):
            self.evaluate(shifts=[self.shift, self.shift])


if __name__ == "__main__":
    unittest.main()
