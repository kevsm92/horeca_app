"""Synthetic regression coverage for captured-sales hourly time series."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from manager_sales_hourly_series import captured_sales_hourly_series

class SalesHourlyTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, role="manager", venue_id="synthetic-a")
        self.start = datetime(2026, 11, 28, 10, tzinfo=timezone.utc)
        self.end = self.start + timedelta(hours=2)
        self.now = self.end

    def series(self, settlements):
        return captured_sales_hourly_series(principal=self.principal, settlements=settlements,
                                            start=self.start, end=self.end, as_of=self.now)

    def event(self, **overrides):
        return {"venue_id": "synthetic-a", "id": "a", "state": "captured",
                "amount_cents": 2000, "occurred_at": self.start, **overrides}

    def test_capture_refund_boundary_and_tenant(self):
        rows = [self.event(), self.event(id="b", state="refunded", amount_cents=350,
                                         occurred_at=self.start + timedelta(hours=1)),
                self.event(id="c", occurred_at=self.end),
                self.event(id="other", venue_id="synthetic-b", amount_cents=999999)]
        result = self.series(rows)
        self.assertEqual([b["net_captured_cents"] for b in result["hours"]], [2000, -350])
        self.assertEqual([b["captures"] for b in result["hours"]], [1, 0])
        self.assertEqual([b["refunds"] for b in result["hours"]], [0, 1])
        self.assertFalse(result["is_live"])

    def test_unconnected_distinct_from_zero(self):
        self.assertIsNone(self.series(None)["hours"][0]["net_captured_cents"])
        self.assertEqual(self.series([])["hours"][0]["net_captured_cents"], 0)

    def test_auth_and_tenant_required(self):
        for changes in ({"role": "staff"}, {"authenticated": False}, {"venue_id": ""}):
            p = SimpleNamespace(authenticated=True, role="manager", venue_id="synthetic-a")
            for key, value in changes.items():
                setattr(p, key, value)
            with self.assertRaises(PermissionError):
                captured_sales_hourly_series(principal=p, settlements=[], start=self.start,
                                             end=self.end, as_of=self.now)

    def test_bad_settlements_fail_closed(self):
        for records in ([self.event(), self.event()], [self.event(amount_cents=True)],
                        [self.event(state="authorized")],
                        [self.event(occurred_at=self.start.replace(tzinfo=None))],
                        [self.event(occurred_at=self.now + timedelta(seconds=1))]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                self.series(records)

    def test_invalid_window(self):
        for end in (self.start, self.start + timedelta(hours=169), self.start + timedelta(minutes=90)):
            with self.assertRaises(ValueError):
                captured_sales_hourly_series(principal=self.principal, settlements=[], start=self.start,
                                             end=end, as_of=self.now)

if __name__ == "__main__":
    unittest.main()
