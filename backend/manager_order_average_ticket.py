"""Offline manager accepted-order average ticket, not captured revenue."""
from datetime import datetime, timedelta

def average_ticket_by_hour(*, principal, series):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(series, dict) or series.get("venue_id") != venue or series.get("is_live") is not False or series.get("currency") != "EUR" or series.get("captured_revenue") is not None:
        raise ValueError("untrusted series")
    status = series.get("status")
    if status not in ("available", "unavailable") or series.get("source") != ("trusted_order_records" if status == "available" else "not_connected"):
        raise ValueError("untrusted source")
    hours = series.get("hours")
    if not isinstance(hours, list) or not 1 <= len(hours) <= 168:
        raise ValueError("invalid hours")
    output, previous = [], None
    for row in hours:
        if not isinstance(row, dict):
            raise ValueError("invalid bucket")
        try:
            stamp = datetime.fromisoformat(row["hour_start_utc"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("invalid timestamp") from None
        if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0) or stamp.minute or stamp.second or stamp.microsecond:
            raise ValueError("UTC hour required")
        if previous is not None and stamp != previous + timedelta(hours=1):
            raise ValueError("noncontiguous hours")
        previous = stamp
        count, cents = row.get("accepted_orders"), row.get("accepted_value_cents")
        if status == "unavailable":
            if count is not None or cents is not None:
                raise ValueError("unavailable must remain null")
        elif type(count) is not int or count < 0 or type(cents) is not int or cents < 0 or (count == 0 and cents != 0):
            raise ValueError("invalid accepted order totals")
        output.append({"hour_start_utc": stamp.isoformat(),
                       "average_ticket_cents": cents // count if status == "available" and count else None,
                       "accepted_orders": count})
    return {"venue_id": venue, "status": status, "source": series["source"], "currency": "EUR",
            "is_live": False, "captured_revenue": None, "hours": output,
            "rounding": "floor_integer_cents", "metric": "accepted_order_value_not_captured_revenue"}


if __name__ == "__main__":
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
            self.s = {"venue_id": "fictional-a", "is_live": False, "currency": "EUR",
                      "captured_revenue": None, "status": "available", "source": "trusted_order_records",
                      "hours": [{"hour_start_utc": "2026-11-30T08:00:00+00:00", "accepted_orders": 3,
                                 "accepted_value_cents": 1000},
                                {"hour_start_utc": "2026-11-30T09:00:00+00:00", "accepted_orders": 0,
                                 "accepted_value_cents": 0}]}

        def test_average_and_empty(self):
            result = average_ticket_by_hour(principal=self.p, series=self.s)
            self.assertEqual([h["average_ticket_cents"] for h in result["hours"]], [333, None])
            self.assertIsNone(result["captured_revenue"])

        def test_missing_source_is_not_zero(self):
            self.s.update(status="unavailable", source="not_connected")
            for row in self.s["hours"]:
                row.update(accepted_orders=None, accepted_value_cents=None)
            self.assertIsNone(average_ticket_by_hour(principal=self.p, series=self.s)["hours"][0]["average_ticket_cents"])

        def test_authorization_and_tenant(self):
            with self.assertRaises(PermissionError):
                average_ticket_by_hour(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"), series=self.s)
            with self.assertRaises(ValueError):
                average_ticket_by_hour(principal=SimpleNamespace(authenticated=True, role="manager", venue_id="other"), series=self.s)

        def test_rejects_bad_money_and_gap(self):
            self.s["hours"][0]["accepted_orders"] = True
            with self.assertRaises(ValueError):
                average_ticket_by_hour(principal=self.p, series=self.s)
            self.s["hours"][0]["accepted_orders"] = 3
            self.s["hours"][1]["hour_start_utc"] = "2026-11-30T11:00:00+00:00"
            with self.assertRaises(ValueError):
                average_ticket_by_hour(principal=self.p, series=self.s)

    unittest.main(verbosity=2)
