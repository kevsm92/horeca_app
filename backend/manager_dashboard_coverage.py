"""Manager-only offline KPI field coverage, not live-data freshness."""
from datetime import datetime
from manager_dashboard_snapshot import METRICS

def dashboard_coverage(*, principal, dashboard):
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
        raise ValueError("invalid snapshot timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("aware timestamp required")
    metrics = dashboard.get("metrics")
    expected = {key for keys in METRICS.values() for key in keys}
    if not isinstance(metrics, dict) or set(metrics) != expected:
        raise ValueError("incomplete dashboard contract")
    counts = {"available": 0, "unavailable": 0}
    for key, item in metrics.items():
        if not isinstance(item, dict) or item.get("status") not in counts:
            raise ValueError("invalid metric status")
        status = item["status"]
        value = item.get("value_cents") if key in ("accepted_order_value", "captured_revenue") else item.get("value")
        if status == "unavailable" and value is not None:
            raise ValueError("unavailable metric cannot have value")
        if status == "available" and (type(value) is not int or value < 0):
            raise ValueError("available metric requires nonnegative integer")
        counts[status] += 1
    return {"venue_id": venue, "as_of_utc": stamp, "is_live": False,
            "available_metrics": counts["available"], "unavailable_metrics": counts["unavailable"],
            "total_metrics": len(expected), "status": "complete" if counts["unavailable"] == 0 else "partial",
            "meaning": "offline_snapshot_field_coverage_not_live_freshness"}
