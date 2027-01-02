import unittest
from workforce_complementary_suppression import suppress_complementary_total


class ComplementarySuppressionTests(unittest.TestCase):
    def test_suppresses_total_when_component_is_hidden(self):
        source = {
            "total": {"status": "available", "value": 8},
            "a": {"status": "suppressed_small_cohort", "value": None},
            "b": {"status": "available", "value": 5},
        }
        result = suppress_complementary_total(source, total_key="total", component_keys=["a", "b"])
        self.assertEqual(result["total"], {"status": "suppressed_complementary", "value": None})
        self.assertEqual(result["a"]["status"], "suppressed_small_cohort")
        self.assertEqual(source["total"]["value"], 8)

    def test_preserves_total_when_all_components_visible(self):
        source = {
            "total": {"status": "available", "value": 8},
            "a": {"status": "available", "value": 3},
            "b": {"status": "available", "value": 5},
        }
        result = suppress_complementary_total(source, total_key="total", component_keys=["a", "b"])
        self.assertEqual(result["total"]["value"], 8)

    def test_unavailable_is_not_zero_or_suppression(self):
        source = {
            "total": {"status": "unavailable", "value": None},
            "a": {"status": "suppressed_small_cohort", "value": None},
            "b": {"status": "available", "value": 5},
        }
        result = suppress_complementary_total(source, total_key="total", component_keys=["a", "b"])
        self.assertEqual(result["total"]["status"], "unavailable")

    def test_rejects_malformed_or_boolean_values(self):
        bad = (
            {"status": "available", "value": True},
            {"status": "available", "value": -1},
            {"status": "unavailable", "value": 0},
            {"status": "unknown", "value": None},
        )
        for record in bad:
            with self.subTest(record=record), self.assertRaises(ValueError):
                suppress_complementary_total(
                    {"total": {"status": "available", "value": 8}, "a": record},
                    total_key="total", component_keys=["a"],
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
