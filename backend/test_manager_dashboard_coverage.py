"""Focused synthetic tests for offline dashboard coverage."""
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from manager_dashboard_snapshot import compose_dashboard
from manager_dashboard_coverage import dashboard_coverage

class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
        self.d = compose_dashboard(principal=self.p, as_of=datetime(2026, 11, 29, tzinfo=timezone.utc), snapshots={})

    def test_missing_not_zero(self):
        result = dashboard_coverage(principal=self.p, dashboard=self.d)
        self.assertEqual(result["available_metrics"], 0)
        self.assertEqual(result["unavailable_metrics"], result["total_metrics"])
        self.assertEqual(result["status"], "partial")

    def test_zero_is_available(self):
        self.d["metrics"]["accepted_orders"] = {"status": "available", "value": 0}
        self.assertEqual(dashboard_coverage(principal=self.p, dashboard=self.d)["available_metrics"], 1)

    def test_reject_cross_venue_and_staff(self):
        with self.assertRaises(PermissionError):
            dashboard_coverage(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"), dashboard=self.d)
        with self.assertRaises(ValueError):
            dashboard_coverage(principal=self.p, dashboard={**self.d, "venue_id": "fictional-b"})

    def test_reject_invalid_metric_and_live(self):
        self.d["metrics"]["accepted_orders"] = {"status": "available", "value": True}
        with self.assertRaises(ValueError):
            dashboard_coverage(principal=self.p, dashboard=self.d)
        self.d["metrics"]["accepted_orders"] = {"status": "unavailable", "value": None}
        with self.assertRaises(ValueError):
            dashboard_coverage(principal=self.p, dashboard={**self.d, "is_live": True})

if __name__ == "__main__":
    unittest.main()
