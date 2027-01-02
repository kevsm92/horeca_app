import unittest
from datetime import datetime, timezone
from manager_kpi import project_manager_kpis

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)

class ManagerKpiTests(unittest.TestCase):
    def test_missing_is_not_zero(self):
        metrics = project_manager_kpis({"accepted_orders": 0}, observed_at=NOW, source="synthetic", venue_id="fictional-venue")["metrics"]
        self.assertEqual(metrics["accepted_orders"], {"status": "available", "value": 0})
        self.assertEqual(metrics["captured_sales_cents"], {"status": "unavailable", "value": None})

    def test_rejects_untrusted_inputs(self):
        for counters in ({"accepted_orders": -1}, {"accepted_orders": True}, {"foreign": 1}, {"captured_sales_cents": 1.5}):
            with self.subTest(counters=counters), self.assertRaises(ValueError):
                project_manager_kpis(counters, observed_at=NOW, source="verified", venue_id="v")
        with self.assertRaises(ValueError):
            project_manager_kpis({}, observed_at=NOW.replace(tzinfo=None), source="verified", venue_id="v")
        with self.assertRaises(ValueError):
            project_manager_kpis({}, observed_at=NOW, source="live", venue_id="v")
        with self.assertRaises(ValueError):
            project_manager_kpis({}, observed_at=NOW, source="verified", venue_id="")

if __name__ == "__main__":
    unittest.main()
