import unittest
from types import SimpleNamespace
from manager_dashboard_comparison import COUNT_KEYS, compare_counts

def snap(value=3, venue="fictional-a", at="2026-11-29T22:00:00+00:00"):
    return {"venue_id": venue, "as_of_utc": at, "source": "offline_trusted_snapshots", "is_live": False,
            "metrics": {k: {"status": "available", "value": value} for k in COUNT_KEYS}}

class Tests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
        self.a = snap(5)
        self.b = snap(3, at="2026-11-28T22:00:00+00:00")

    def run_comparison(self):
        return compare_counts(principal=self.p, current=self.a, previous=self.b)

    def test_delta_and_no_live_revenue_claim(self):
        result = self.run_comparison()
        self.assertEqual(result["comparison"]["accepted_orders"]["delta"], 2)
        self.assertFalse(result["is_live"])
        self.assertNotIn("captured_revenue", result["comparison"])

    def test_unavailable_not_zero(self):
        self.b["metrics"]["open_tickets"] = {"status": "unavailable", "value": None}
        self.assertEqual(self.run_comparison()["comparison"]["open_tickets"]["delta"], None)

    def test_tenant_and_role(self):
        self.b["venue_id"] = "fictional-b"
        with self.assertRaises(ValueError): self.run_comparison()
        self.b["venue_id"] = "fictional-a"
        self.p.role = "staff"
        with self.assertRaises(PermissionError): self.run_comparison()

    def test_live_and_time_rejected(self):
        self.a["is_live"] = True
        with self.assertRaises(ValueError): self.run_comparison()
        self.a["is_live"] = False
        self.a["as_of_utc"] = "2026-11-27T22:00:00+00:00"
        with self.assertRaises(ValueError): self.run_comparison()

    def test_negative_boolean_and_unavailable_zero_rejected(self):
        for value in (-1, True):
            self.a["metrics"]["accepted_orders"]["value"] = value
            with self.assertRaises(ValueError): self.run_comparison()
        self.a["metrics"]["accepted_orders"] = {"status": "unavailable", "value": 0}
        with self.assertRaises(ValueError): self.run_comparison()

if __name__ == "__main__":
    unittest.main()
