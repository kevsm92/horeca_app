import unittest
from manager_workforce_privacy import suppress_small_workforce_cohorts


class WorkforcePrivacyTests(unittest.TestCase):
    def test_suppresses_small_counts_and_preserves_safe_counts(self):
        rows = [{"hour": "10", "staff_count": 1}, {"hour": "11", "staff_count": 3}]
        result = suppress_small_workforce_cohorts(rows)
        self.assertIsNone(result[0]["staff_count"])
        self.assertEqual(result[0]["staff_count_status"], "suppressed_small_cohort")
        self.assertEqual(result[1]["staff_count"], 3)
        self.assertEqual(result[1]["staff_count_status"], "available")
        self.assertEqual(rows[0]["staff_count"], 1)

    def test_unavailable_is_not_zero(self):
        self.assertEqual(suppress_small_workforce_cohorts([{"staff_count": None}])[0]["staff_count_status"], "unavailable")

    def test_invalid_values_rejected(self):
        for value in (True, -1, 1.5, "2"):
            with self.assertRaises(ValueError):
                suppress_small_workforce_cohorts([{"staff_count": value}])
        for threshold in (True, 1, 1.5):
            with self.assertRaises(ValueError):
                suppress_small_workforce_cohorts([], minimum_cohort=threshold)

    def test_rejects_non_list_or_non_object(self):
        with self.assertRaises(ValueError):
            suppress_small_workforce_cohorts({})
        with self.assertRaises(ValueError):
            suppress_small_workforce_cohorts([None])


if __name__ == "__main__":
    unittest.main(verbosity=2)
