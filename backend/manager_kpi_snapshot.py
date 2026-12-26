"""Manager KPI snapshot contract (offline Python foundation, no HTTP exposure).

Only verified, venue-scoped source counts may be shown as available. An absent
source is never interpreted as zero. No revenue inference from order value.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

METRICS = frozenset({"clocked_in_staff", "scheduled_shifts", "accepted_orders", "open_kitchen_tickets", "occupied_tables", "captured_sales_cents"})


@dataclass(frozen=True)
class ManagerContext:
    venue_id: str
    role: str
    authenticated: bool


@dataclass(frozen=True)
class VerifiedMetric:
    venue_id: str
    name: str
    value: int
    observed_at: datetime
    source: str


def manager_snapshot(context: ManagerContext, observations: list[VerifiedMetric], *, now: datetime) -> dict:
    """Produce explicit available/unavailable states from trusted source records.

    Callers MUST derive context from server-side authentication and construct
    observations only from trusted venue-filtered queries, never request JSON.
    """
    if not context.authenticated or context.role not in {"manager", "owner"} or not context.venue_id:
        raise PermissionError("manager authorization required")
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone aware")
    results = {name: {"status": "unavailable", "value": None, "observed_at": None, "source": None}
               for name in sorted(METRICS)}
    for item in observations:
        if item.venue_id != context.venue_id:
            raise PermissionError("cross-venue observation rejected")
        if item.name not in METRICS or type(item.value) is not int or item.value < 0:
            raise ValueError("invalid metric")
        if not item.source or not item.source.strip():
            raise ValueError("verified source required")
        if item.observed_at.tzinfo is None or item.observed_at.utcoffset() is None or item.observed_at > now:
            raise ValueError("invalid observation time")
        if results[item.name]["status"] != "unavailable":
            raise ValueError("duplicate metric")
        results[item.name] = {"status": "available", "value": item.value,
                              "observed_at": item.observed_at.isoformat(), "source": item.source}
    return {"venue_id": context.venue_id, "generated_at": now.isoformat(), "metrics": results,
            "data_mode": "verified-source-only"}


if __name__ == "__main__":
    import unittest

    class ContractTests(unittest.TestCase):
        def setUp(self):
            self.now = datetime(2026, 11, 30, 13, tzinfo=timezone.utc)
            self.manager = ManagerContext("venue-a", "manager", True)

        def test_missing_is_not_zero(self):
            snapshot = manager_snapshot(self.manager, [], now=self.now)
            self.assertIsNone(snapshot["metrics"]["accepted_orders"]["value"])
            self.assertEqual(snapshot["metrics"]["accepted_orders"]["status"], "unavailable")

        def test_verified_zero_is_available(self):
            item = VerifiedMetric("venue-a", "accepted_orders", 0, self.now, "orders-query-v1")
            self.assertEqual(manager_snapshot(self.manager, [item], now=self.now)["metrics"]["accepted_orders"]["value"], 0)

        def test_tenant_rejected(self):
            with self.assertRaises(PermissionError):
                manager_snapshot(self.manager, [VerifiedMetric("venue-b", "accepted_orders", 3, self.now, "db")], now=self.now)

        def test_unauthorized_rejected(self):
            for context in [ManagerContext("venue-a", "staff", True), ManagerContext("venue-a", "manager", False)]:
                with self.assertRaises(PermissionError):
                    manager_snapshot(context, [], now=self.now)

        def test_bad_values_and_future_times_rejected(self):
            for value in [-1, True]:
                with self.assertRaises(ValueError):
                    manager_snapshot(self.manager, [VerifiedMetric("venue-a", "accepted_orders", value, self.now, "db")], now=self.now)
            with self.assertRaises(ValueError):
                manager_snapshot(self.manager, [VerifiedMetric("venue-a", "accepted_orders", 1, datetime(2026,12,1,tzinfo=timezone.utc), "db")], now=self.now)

        def test_duplicates_rejected(self):
            item = VerifiedMetric("venue-a", "accepted_orders", 1, self.now, "db")
            with self.assertRaises(ValueError):
                manager_snapshot(self.manager, [item, item], now=self.now)

    unittest.main(verbosity=2)
