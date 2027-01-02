"""Offline manager peak-hour summary; accepted orders are not captured revenue."""
from datetime import datetime, timedelta

def order_peak_hour(*, principal, series):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(series, dict) or series.get("venue_id") != venue or series.get("is_live") is not False or series.get("currency") != "EUR" or series.get("captured_revenue") is not None:
        raise ValueError("untrusted series")
    status = series.get("status")
    if status not in ("available", "unavailable") or series.get("source") != ("trusted_order_records" if status == "available" else "not_connected"):
        raise ValueError("invalid source")
    hours = series.get("hours")
    if not isinstance(hours, list) or not 1 <= len(hours) <= 168:
        raise ValueError("invalid hours")
    previous, peak = None, None
    for row in hours:
        if not isinstance(row, dict):
            raise ValueError("invalid bucket")
        try:
            stamp = datetime.fromisoformat(row["hour_start_utc"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("invalid timestamp") from None
        if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0) or any((stamp.minute, stamp.second, stamp.microsecond)):
            raise ValueError("UTC hour required")
        if previous is not None and stamp != previous + timedelta(hours=1):
            raise ValueError("non-contiguous hours")
        previous = stamp
        count, cents = row.get("accepted_orders"), row.get("accepted_value_cents")
        if status == "unavailable":
            if count is not None or cents is not None:
                raise ValueError("unavailable must not be zero")
        elif type(count) is not int or count < 0 or type(cents) is not int or cents < 0:
            raise ValueError("invalid totals")
        elif peak is None or count > peak["accepted_orders"]:
            peak = {"hour_start_utc": stamp.isoformat(), "accepted_orders": count, "accepted_value_cents": cents}
    return {"venue_id": venue, "status": status, "source": series["source"], "is_live": False,
            "peak": peak, "hours_observed": len(hours), "captured_revenue": None}


if __name__ == "__main__":
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
            self.s = {"venue_id": "fictional-a", "is_live": False, "currency": "EUR",
                      "captured_revenue": None, "source": "trusted_order_records", "status": "available",
                      "hours": [{"hour_start_utc": f"2026-11-30T{h:02d}:00:00+00:00",
                                 "accepted_orders": n, "accepted_value_cents": n * 1250}
                                for h, n in [(8, 2), (9, 5), (10, 5)]]}

        def test_earliest_peak_tie(self):
            self.assertEqual(order_peak_hour(principal=self.p, series=self.s)["peak"]["hour_start_utc"], "2026-11-30T09:00:00+00:00")

        def test_missing_source_not_zero(self):
            self.s.update(source="not_connected", status="unavailable")
            for row in self.s["hours"]:
                row.update(accepted_orders=None, accepted_value_cents=None)
            self.assertIsNone(order_peak_hour(principal=self.p, series=self.s)["peak"])

        def test_auth_and_tenant(self):
            with self.assertRaises(PermissionError):
                order_peak_hour(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"), series=self.s)
            with self.assertRaises(ValueError):
                order_peak_hour(principal=SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-b"), series=self.s)

        def test_gap_and_boolean_rejected(self):
            self.s["hours"][1]["hour_start_utc"] = "2026-11-30T11:00:00+00:00"
            with self.assertRaises(ValueError):
                order_peak_hour(principal=self.p, series=self.s)
            self.s["hours"][1]["hour_start_utc"] = "2026-11-30T09:00:00+00:00"
            self.s["hours"][1]["accepted_orders"] = True
            with self.assertRaises(ValueError):
                order_peak_hour(principal=self.p, series=self.s)

    unittest.main(verbosity=2)
