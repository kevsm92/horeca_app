"""Offline manager KPI percentage change; zero baseline is undefined."""
from manager_kpi_delta import compare_kpi_periods


def percentage_change(*, principal, current, previous, metric):
    comparison = compare_kpi_periods(principal=principal, current=current,
                                     previous=previous, metric=metric)
    if comparison["status"] == "unavailable":
        return {**comparison, "percentage_status": "unavailable", "basis_points": None}
    entry = previous["metrics"][metric]
    baseline = entry["value_cents"] if comparison["unit"] == "EUR_cents" else entry["value"]
    if baseline == 0:
        return {**comparison, "percentage_status": "undefined_zero_baseline", "basis_points": None}
    numerator = comparison["delta"] * 10000
    magnitude = (abs(numerator) * 2 + baseline) // (2 * baseline)
    return {**comparison, "percentage_status": "available",
            "basis_points": magnitude if numerator >= 0 else -magnitude}


if __name__ == "__main__":
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
            base = {"venue_id": "fictional-a", "is_live": False, "source": "offline_trusted_snapshots"}
            self.current = dict(base, as_of_utc="2026-11-29T01:00:00+00:00", metrics={"accepted_orders": {"status": "available", "value": 3}})
            self.previous = dict(base, as_of_utc="2026-11-29T00:00:00+00:00", metrics={"accepted_orders": {"status": "available", "value": 2}})

        def test_positive_and_negative(self):
            self.assertEqual(percentage_change(principal=self.p, current=self.current, previous=self.previous, metric="accepted_orders")["basis_points"], 5000)
            self.current["metrics"]["accepted_orders"]["value"] = 1
            self.assertEqual(percentage_change(principal=self.p, current=self.current, previous=self.previous, metric="accepted_orders")["basis_points"], -5000)

        def test_zero_and_unavailable(self):
            self.previous["metrics"]["accepted_orders"]["value"] = 0
            self.assertEqual(percentage_change(principal=self.p, current=self.current, previous=self.previous, metric="accepted_orders")["percentage_status"], "undefined_zero_baseline")
            self.previous["metrics"]["accepted_orders"] = {"status": "unavailable", "value": None}
            self.assertIsNone(percentage_change(principal=self.p, current=self.current, previous=self.previous, metric="accepted_orders")["basis_points"])

        def test_auth_and_venue(self):
            with self.assertRaises(PermissionError):
                percentage_change(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"), current=self.current, previous=self.previous, metric="accepted_orders")
            with self.assertRaises(ValueError):
                percentage_change(principal=self.p, current=dict(self.current, venue_id="fictional-b"), previous=self.previous, metric="accepted_orders")

        def test_money_integer_cents(self):
            self.current["metrics"] = {"accepted_order_value": {"status": "available", "value_cents": 125}}
            self.previous["metrics"] = {"accepted_order_value": {"status": "available", "value_cents": 100}}
            self.assertEqual(percentage_change(principal=self.p, current=self.current, previous=self.previous, metric="accepted_order_value")["basis_points"], 2500)

    unittest.main(verbosity=2)
