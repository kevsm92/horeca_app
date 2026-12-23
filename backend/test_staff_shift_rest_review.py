import unittest
from datetime import datetime, timedelta, timezone

from staff_shift_rest_review import review_inter_shift_rest


class RestReviewTests(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2026, 12, 23, 8, tzinfo=timezone.utc)

    def shift(self, ident, start, end, staff="fictional-1", venue="v1"):
        return {"id": ident, "staff_id": staff, "venue_id": venue,
                "start_utc": self.base + timedelta(minutes=start),
                "end_utc": self.base + timedelta(minutes=end)}

    def test_short_rest_flagged_for_human_review(self):
        result = review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=660,
            shifts=[self.shift("a", 0, 480), self.shift("b", 1080, 1500)])
        self.assertEqual(result["state"], "advisory_only")
        self.assertEqual(result["reviews"][0]["rest_minutes"], 600)
        self.assertEqual(result["reviews"][0]["reason"], "short_rest")

    def test_threshold_is_configurable_and_boundary_is_allowed(self):
        result = review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=600,
            shifts=[self.shift("a", 0, 480), self.shift("b", 1080, 1500)])
        self.assertEqual(result["reviews"], [])

    def test_overlap_flagged_not_hidden(self):
        result = review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=600,
            shifts=[self.shift("a", 0, 600), self.shift("b", 540, 900)])
        self.assertEqual(result["reviews"][0]["reason"], "overlap")
        self.assertEqual(result["reviews"][0]["rest_minutes"], -60)

    def test_nested_shift_does_not_hide_later_overlap(self):
        result = review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=600,
            shifts=[self.shift("long", 0, 720), self.shift("nested", 60, 120),
                    self.shift("later", 240, 300)])
        self.assertEqual(len(result["reviews"]), 2)
        self.assertEqual(result["reviews"][1]["shift_ids"], ["long", "later"])
        self.assertEqual(result["reviews"][1]["reason"], "overlap")

    def test_other_staff_and_venue_rows_not_leaked(self):
        result = review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=600,
            shifts=[self.shift("a", 0, 480),
                    self.shift("b", 540, 900, staff="fictional-2")])
        self.assertEqual(result["reviews"], [])
        with self.assertRaises(PermissionError):
            review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=600,
                shifts=[self.shift("x", 0, 480, venue="v2")])

    def test_naive_or_invalid_interval_rejected(self):
        bad = self.shift("a", 0, 480)
        bad["start_utc"] = bad["start_utc"].replace(tzinfo=None)
        with self.assertRaises(ValueError):
            review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=600, shifts=[bad])

    def test_missing_source_and_invalid_policy_rejected(self):
        with self.assertRaises(ValueError):
            review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=600, shifts=None)
        with self.assertRaises(ValueError):
            review_inter_shift_rest(venue_id="v1", minimum_rest_minutes=True, shifts=[])


if __name__ == "__main__":
    unittest.main()
