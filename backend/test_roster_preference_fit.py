import unittest
from datetime import datetime, timezone, timedelta
from backend.roster_preference_fit import preferred_window_warnings


class PreferredWindowFitTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2027, 1, 4, 9, tzinfo=timezone.utc)
        self.shift = {"shift_id": "shift-1", "venue_id": "venue-a", "staff_id": "staff-1",
                      "starts_at": self.start, "ends_at": self.start + timedelta(hours=4)}
        self.preference = {"request_id": "pref-1", "venue_id": "venue-a", "staff_id": "staff-1",
                           "kind": "preferred", "status": "accepted",
                           "starts_at": self.start - timedelta(hours=1),
                           "ends_at": self.start + timedelta(hours=5)}

    def evaluate(self, shifts=None, requests=None):
        return preferred_window_warnings(venue_id="venue-a",
            shifts=[self.shift] if shifts is None else shifts,
            requests=[self.preference] if requests is None else requests)

    def test_shift_inside_accepted_preference_has_no_warning(self):
        self.assertEqual(self.evaluate()["warnings"], [])

    def test_shift_outside_accepted_preference_warns_without_blocking(self):
        result = self.evaluate(shifts=[dict(self.shift, starts_at=self.start - timedelta(hours=2))])
        self.assertEqual(result["warnings"][0]["reason"], "outside_accepted_preferred_window")
        self.assertTrue(result["advisory_only"])
        self.assertFalse(result["publication_blocked"])

    def test_pending_declined_and_withdrawn_preferences_are_not_applied(self):
        for status in ("pending", "declined", "withdrawn"):
            result = self.evaluate(shifts=[dict(self.shift, starts_at=self.start - timedelta(hours=2))],
                                   requests=[dict(self.preference, status=status)])
            self.assertEqual(result["warnings"], [])

    def test_any_accepted_window_may_contain_the_shift(self):
        second = dict(self.preference, request_id="pref-2",
                      starts_at=self.start - timedelta(hours=2),
                      ends_at=self.start + timedelta(hours=5))
        result = self.evaluate(shifts=[dict(self.shift, starts_at=self.start - timedelta(hours=1))],
                               requests=[self.preference, second])
        self.assertEqual(result["warnings"], [])

    def test_other_venue_records_are_ignored(self):
        result = self.evaluate(shifts=[dict(self.shift, venue_id="venue-b")],
                               requests=[dict(self.preference, venue_id="venue-b")])
        self.assertEqual(result["warnings"], [])

    def test_naive_or_nonpositive_intervals_fail_closed(self):
        with self.assertRaises(ValueError):
            self.evaluate(shifts=[dict(self.shift, starts_at=datetime(2027, 1, 4, 9))])
        with self.assertRaises(ValueError):
            self.evaluate(requests=[dict(self.preference, starts_at=self.start,
                                          ends_at=self.start - timedelta(hours=1))])

    def test_duplicate_shift_ids_rejected(self):
        with self.assertRaises(ValueError):
            self.evaluate(shifts=[self.shift, self.shift])


if __name__ == "__main__":
    unittest.main()
