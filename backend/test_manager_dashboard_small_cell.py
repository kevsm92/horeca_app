import unittest
from types import SimpleNamespace
from manager_dashboard_small_cell import suppress_small_staff_counts


class SmallCellPrivacyTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a")
        self.dashboard = {
            "venue_id": "venue-a", "is_live": False,
            "source": "offline_trusted_snapshots",
            "metrics": {
                "clocked_in_staff": {"status": "available", "value": 2},
                "scheduled_staff": {"status": "available", "value": 3},
                "upcoming_shifts": {"status": "available", "value": 0},
                "occupied_tables": {"status": "available", "value": 2},
            },
        }

    def test_suppresses_only_positive_small_staff_counts(self):
        result = suppress_small_staff_counts(principal=self.principal, dashboard=self.dashboard)
        self.assertEqual(result["metrics"]["clocked_in_staff"],
                         {"status": "suppressed", "value": None, "reason": "small_cell_privacy"})
        self.assertEqual(result["metrics"]["scheduled_staff"]["value"], 3)
        self.assertEqual(result["metrics"]["upcoming_shifts"]["value"], 0)
        self.assertEqual(result["metrics"]["occupied_tables"]["value"], 2)
        self.assertEqual(self.dashboard["metrics"]["clocked_in_staff"]["value"], 2)

    def test_unavailable_is_not_rewritten(self):
        self.dashboard["metrics"]["clocked_in_staff"] = {"status": "unavailable", "value": None}
        result = suppress_small_staff_counts(principal=self.principal, dashboard=self.dashboard)
        self.assertEqual(result["metrics"]["clocked_in_staff"]["status"], "unavailable")

    def test_rejects_non_manager_and_cross_venue(self):
        with self.assertRaises(PermissionError):
            suppress_small_staff_counts(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="venue-a"), dashboard=self.dashboard)
        with self.assertRaises(ValueError):
            suppress_small_staff_counts(principal=self.principal, dashboard={**self.dashboard, "venue_id": "venue-b"})

    def test_rejects_live_and_invalid_threshold(self):
        with self.assertRaises(ValueError):
            suppress_small_staff_counts(principal=self.principal, dashboard={**self.dashboard, "is_live": True})
        with self.assertRaises(ValueError):
            suppress_small_staff_counts(principal=self.principal, dashboard=self.dashboard, minimum=1)

    def test_rejects_invalid_count(self):
        self.dashboard["metrics"]["clocked_in_staff"]["value"] = True
        with self.assertRaises(ValueError):
            suppress_small_staff_counts(principal=self.principal, dashboard=self.dashboard)


if __name__ == "__main__":
    unittest.main()
