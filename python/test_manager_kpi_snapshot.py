"""Focused offline contract tests; run: python -m unittest discover -s python -p 'test_manager_kpi_snapshot.py'."""
import unittest
from datetime import datetime, timezone, timedelta
from manager_kpi_snapshot import Reading, build_snapshot

NOW = datetime(2026, 12, 2, 8, tzinfo=timezone.utc)

class SnapshotTests(unittest.TestCase):
    def test_missing_is_unavailable_not_zero(self):
        value = build_snapshot("fictional-venue", NOW, [])["metrics"]["captured_sales_cents"]
        self.assertEqual(value["status"], "unavailable")
        self.assertIsNone(value["value"])

    def test_verified_zero(self):
        value = build_snapshot("fictional-venue", NOW, [Reading("open_tickets", 0, NOW, "synthetic-store", True)])["metrics"]["open_tickets"]
        self.assertEqual(value["status"], "available")
        self.assertEqual(value["value"], 0)

    def test_unverified_not_leaked(self):
        value = build_snapshot("fictional-venue", NOW, [Reading("clocked_in_staff", 5, NOW, "demo")])["metrics"]["clocked_in_staff"]
        self.assertIsNone(value["value"])

    def test_reject_invalid(self):
        invalid = [Reading("open_tickets", -1, NOW, "x", True),
                   Reading("open_tickets", True, NOW, "x", True),
                   Reading("open_tickets", 1, NOW + timedelta(seconds=1), "x", True),
                   Reading("open_tickets", 1, None, "x", True)]
        for reading in invalid:
            with self.subTest(reading=reading), self.assertRaises(ValueError):
                build_snapshot("v", NOW, [reading])

    def test_reject_duplicate_and_unscoped(self):
        reading = Reading("open_tickets", 1, NOW, "x", True)
        with self.assertRaises(ValueError):
            build_snapshot("v", NOW, [reading, reading])
        with self.assertRaises(ValueError):
            build_snapshot("", NOW, [])

if __name__ == "__main__":
    unittest.main()
