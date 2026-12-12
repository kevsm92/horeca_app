"""Offline manager KPI freshness mask. Never promotes data to live."""
from copy import deepcopy
from datetime import datetime

DOMAINS = {
    "staff": ("scheduled_staff", "clocked_in_staff"),
    "orders": ("accepted_orders", "accepted_order_value", "captured_revenue"),
    "kitchen": ("open_tickets",),
    "tables": ("occupied_tables",),
    "reservations": ("upcoming_reservations", "seated_reservations"),
}

def mask_stale_dashboard(*, principal, dashboard, watermarks):
    if getattr(principal, "authenticated", False) is not True or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(dashboard, dict) or not isinstance(watermarks, dict):
        raise ValueError("invalid input")
    if any(obj.get("venue_id") != venue or obj.get("is_live") is not False for obj in (dashboard, watermarks)):
        raise ValueError("untrusted venue or live input")
    if dashboard.get("source") != "offline_trusted_snapshots" or watermarks.get("source") != "offline_observation_metadata":
        raise ValueError("untrusted source")
    stamp = dashboard.get("as_of_utc")
    if stamp != watermarks.get("as_of_utc") or not isinstance(stamp, str):
        raise ValueError("snapshot instant mismatch")
    try:
        parsed = datetime.fromisoformat(stamp)
    except ValueError:
        raise ValueError("invalid instant") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("aware instant required")
    metrics, marks = dashboard.get("metrics"), watermarks.get("watermarks")
    expected = {k for keys in DOMAINS.values() for k in keys}
    if not isinstance(metrics, dict) or set(metrics) != expected or not isinstance(marks, dict) or set(marks) != set(DOMAINS):
        raise ValueError("incomplete source contract")
    result = deepcopy(dashboard)
    for domain, keys in DOMAINS.items():
        mark = marks[domain]
        if not isinstance(mark, dict) or mark.get("status") not in ("fresh", "stale", "unavailable"):
            raise ValueError("invalid watermark")
        for key in keys:
            item = metrics[key]
            if not isinstance(item, dict) or item.get("status") not in ("available", "unavailable"):
                raise ValueError("invalid metric")
            if item["status"] == "unavailable" and (item.get("value") is not None or item.get("value_cents") is not None):
                raise ValueError("unavailable metric has value")
            if mark["status"] != "fresh":
                result["metrics"][key] = {"status": "unavailable", "value": None, "reason": "stale_source" if mark["status"] == "stale" else "missing_source"}
    result["source"] = "offline_freshness_masked_snapshots"
    result["is_live"] = False
    return result
