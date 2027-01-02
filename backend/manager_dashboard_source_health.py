"""Offline source-health summary for manager KPI dashboard; no live claims."""
from datetime import datetime
from manager_dashboard_snapshot import METRICS


def dashboard_source_health(*, principal, dashboard):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(dashboard, dict) or dashboard.get("venue_id") != venue or dashboard.get("is_live") is not False or dashboard.get("source") != "offline_trusted_snapshots":
        raise ValueError("untrusted dashboard")
    stamp = dashboard.get("as_of_utc")
    try:
        parsed = datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        raise ValueError("invalid timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    metrics = dashboard.get("metrics")
    expected = {key for keys in METRICS.values() for key in keys}
    if not isinstance(metrics, dict) or set(metrics) != expected:
        raise ValueError("incomplete dashboard contract")
    sources = []
    for domain, keys in METRICS.items():
        statuses = []
        for key in keys:
            item = metrics[key]
            if not isinstance(item, dict) or item.get("status") not in ("available", "unavailable"):
                raise ValueError("invalid metric state")
            if item["status"] == "unavailable" and (item.get("value") is not None or item.get("value_cents") is not None):
                raise ValueError("unavailable metric has value")
            statuses.append(item["status"])
        state = "available" if all(s == "available" for s in statuses) else ("unavailable" if all(s == "unavailable" for s in statuses) else "partial")
        sources.append({"domain": domain, "status": state, "unavailable_metrics": [k for k, s in zip(keys, statuses) if s == "unavailable"]})
    return {"venue_id": venue, "as_of_utc": stamp, "is_live": False, "sources": sources,
            "ready_source_count": sum(s["status"] == "available" for s in sources),
            "source_count": len(sources)}


if __name__ == "__main__":
    import unittest
    from datetime import timezone
    from types import SimpleNamespace
    from manager_dashboard_snapshot import compose_dashboard

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
            self.now = datetime(2026, 11, 28, 19, tzinfo=timezone.utc)
            self.base = compose_dashboard(principal=self.p, as_of=self.now, snapshots={})

        def test_missing_sources_not_zero_or_live(self):
            result = dashboard_source_health(principal=self.p, dashboard=self.base)
            self.assertEqual(result["ready_source_count"], 0)
            self.assertEqual(result["source_count"], 5)
            self.assertFalse(result["is_live"])
            self.assertTrue(all(s["status"] == "unavailable" for s in result["sources"]))

        def test_partial_source(self):
            self.base["metrics"]["scheduled_staff"] = {"status": "available", "value": 2}
            result = dashboard_source_health(principal=self.p, dashboard=self.base)
            self.assertEqual(result["sources"][0]["status"], "partial")
            self.assertEqual(result["sources"][0]["unavailable_metrics"], ["clocked_in_staff"])

        def test_authorization_and_tenant(self):
            with self.assertRaises(PermissionError):
                dashboard_source_health(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"), dashboard=self.base)
            with self.assertRaises(ValueError):
                dashboard_source_health(principal=SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-b"), dashboard=self.base)

        def test_reject_live_or_invalid_metric(self):
            self.base["is_live"] = True
            with self.assertRaises(ValueError):
                dashboard_source_health(principal=self.p, dashboard=self.base)
            self.base["is_live"] = False
            self.base["metrics"]["accepted_orders"] = {"status": "unavailable", "value": 1}
            with self.assertRaises(ValueError):
                dashboard_source_health(principal=self.p, dashboard=self.base)

    unittest.main(verbosity=2)
