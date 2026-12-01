import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from manager_order_void_kpi import order_void_kpi

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
P = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")

def event(order, kind, **overrides):
    return {"venue_id": "fictional-a", "order_id": order, "kind": kind, "occurred_at": NOW, **overrides}

class Tests(unittest.TestCase):
    def kpi(self, events, principal=P):
        return order_void_kpi(principal=principal, events=events, start=NOW, end=NOW + timedelta(days=1))

    def test_deduplicated_void_rate(self):
        result = self.kpi([event("a", "accepted"), event("b", "accepted"), event("a", "voided"), event("a", "voided"), event("z", "voided")])
        self.assertEqual((result["accepted_orders"], result["voided_orders"], result["void_rate_basis_points"]), (2, 1, 5000))
        self.assertFalse(result["is_live"])

    def test_missing_and_empty(self):
        self.assertEqual(self.kpi(None)["status"], "unavailable")
        self.assertIsNone(self.kpi(None)["accepted_orders"])
        self.assertIsNone(self.kpi([])["void_rate_basis_points"])

    def test_isolation_and_authorization(self):
        with self.assertRaises(ValueError):
            self.kpi([event("a", "accepted", venue_id="fictional-b")])
        with self.assertRaises(PermissionError):
            self.kpi([], SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"))

    def test_half_open_and_aware(self):
        self.assertEqual(self.kpi([event("a", "accepted", occurred_at=NOW + timedelta(days=1))])["accepted_orders"], 0)
        with self.assertRaises(ValueError):
            self.kpi([event("a", "accepted", occurred_at=datetime(2026, 12, 1))])

if __name__ == "__main__":
    unittest.main()
