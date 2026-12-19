"""Offline manager KPI CSV export. Never presents missing data as zero or live."""
import csv
import io
from datetime import datetime
from manager_dashboard_snapshot import METRICS


def _spreadsheet_safe_text(value):
    """Neutralise formula-leading text before spreadsheet applications open CSV."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\\t", "\\r")):
        return "'" + value
    return value


def export_dashboard_csv(*, principal, dashboard):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager access required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(dashboard, dict) or dashboard.get("venue_id") != venue or dashboard.get("is_live") is not False or dashboard.get("source") != "offline_trusted_snapshots":
        raise ValueError("untrusted dashboard")
    stamp = dashboard.get("as_of_utc")
    try:
        parsed = datetime.fromisoformat(stamp)
    except (ValueError, TypeError):
        raise ValueError("invalid timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("aware timestamp required")
    metrics = dashboard.get("metrics")
    expected = {key for keys in METRICS.values() for key in keys}
    if not isinstance(metrics, dict) or set(metrics) != expected:
        raise ValueError("incomplete metrics")
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("venue_id", "as_of_utc", "source", "metric", "status", "value", "unit"))
    for keys in METRICS.values():
        for key in keys:
            item = metrics[key]
            if not isinstance(item, dict) or item.get("status") not in ("available", "unavailable"):
                raise ValueError("invalid metric status")
            money = key in ("accepted_order_value", "captured_revenue")
            value = item.get("value_cents") if money else item.get("value")
            other = item.get("value") if money else item.get("value_cents")
            if other is not None or (item["status"] == "unavailable" and value is not None) or (item["status"] == "available" and (type(value) is not int or value < 0)):
                raise ValueError("invalid metric value")
            writer.writerow((_spreadsheet_safe_text(venue), stamp, "offline_trusted_snapshots", key, item["status"], "" if value is None else value, "EUR_cents" if money else "count"))
    return output.getvalue()


if __name__ == "__main__":
    import unittest
    from datetime import timezone
    from types import SimpleNamespace
    from manager_dashboard_snapshot import compose_dashboard

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
            self.d = compose_dashboard(principal=self.p, as_of=datetime(2026, 11, 29, 18, tzinfo=timezone.utc), snapshots={})

        def test_unavailable_not_zero(self):
            rows = list(csv.DictReader(io.StringIO(export_dashboard_csv(principal=self.p, dashboard=self.d))))
            self.assertEqual(len(rows), len({k for v in METRICS.values() for k in v}))
            self.assertEqual(rows[0]["value"], "")
            self.assertEqual(rows[0]["status"], "unavailable")

        def test_zero_and_money(self):
            self.d["metrics"]["accepted_orders"] = {"status": "available", "value": 0}
            self.d["metrics"]["captured_revenue"] = {"status": "available", "value_cents": 1200}
            rows = {r["metric"]: r for r in csv.DictReader(io.StringIO(export_dashboard_csv(principal=self.p, dashboard=self.d)))}
            self.assertEqual(rows["accepted_orders"]["value"], "0")
            self.assertEqual(rows["captured_revenue"]["unit"], "EUR_cents")

        def test_auth_and_tenant(self):
            with self.assertRaises(PermissionError):
                export_dashboard_csv(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"), dashboard=self.d)
            with self.assertRaises(ValueError):
                export_dashboard_csv(principal=SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-b"), dashboard=self.d)

        def test_formula_leading_venue_id_is_neutralized(self):
            principal = SimpleNamespace(authenticated=True, role="manager", venue_id="=1+1")
            dashboard = dict(self.d, venue_id="=1+1")
            rows = list(csv.DictReader(io.StringIO(export_dashboard_csv(principal=principal, dashboard=dashboard))))
            self.assertEqual(rows[0]["venue_id"], "'=1+1")

        def test_reject_formula_and_bool(self):
            for value in ("=1+1", True):
                self.d["metrics"]["accepted_orders"] = {"status": "available", "value": value}
                with self.assertRaises(ValueError):
                    export_dashboard_csv(principal=self.p, dashboard=self.d)

    unittest.main(verbosity=2)
