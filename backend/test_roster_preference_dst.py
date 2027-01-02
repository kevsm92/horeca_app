import unittest
from datetime import datetime
from roster_preference_dst import classify_local_occurrence


class DstClassificationTests(unittest.TestCase):
    def test_ordinary_local_time_resolves_once(self):
        result = classify_local_occurrence(datetime(2026, 12, 21, 10, 0), "Europe/Brussels")
        self.assertEqual(result["status"], "preference_clear")
        self.assertEqual(result["instant"], "2026-12-21T09:00:00+00:00")

    def test_spring_gap_is_unresolved(self):
        result = classify_local_occurrence(datetime(2027, 3, 28, 2, 30), "Europe/Brussels")
        self.assertEqual((result["status"], result["reason"], result["instant"]),
                         ("preference_unresolved", "dst_gap", None))

    def test_autumn_fold_is_unresolved(self):
        result = classify_local_occurrence(datetime(2027, 10, 31, 2, 30), "Europe/Brussels")
        self.assertEqual((result["status"], result["reason"], result["instant"]),
                         ("preference_unresolved", "dst_fold", None))

    def test_rejects_aware_input(self):
        with self.assertRaises(ValueError):
            classify_local_occurrence(datetime.fromisoformat("2026-12-21T10:00:00+01:00"), "Europe/Brussels")

    def test_rejects_unknown_zone(self):
        with self.assertRaises(ValueError):
            classify_local_occurrence(datetime(2026, 12, 21, 10), "Mars/Olympus")


if __name__ == "__main__":
    unittest.main()
