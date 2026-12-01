"""Offline manager KPI projection; never invents live figures.

Input counters must be obtained by a separately authenticated, venue-scoped
repository query. This module is NOT an HTTP endpoint or authorization layer.
"""
from datetime import datetime, timezone

METRICS = ("clocked_in_staff", "scheduled_shifts", "accepted_orders", "open_tickets", "occupied_tables", "captured_sales_cents")


def project_manager_kpis(counters, *, observed_at, source, venue_id):
    """Return a stable synthetic/offline projection with explicit unavailable fields."""
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    if source not in ("synthetic", "verified"):
        raise ValueError("source must be synthetic or verified")
    if not isinstance(observed_at, datetime) or observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ValueError("observed_at must be timezone aware")
    if not isinstance(counters, dict) or set(counters) - set(METRICS):
        raise ValueError("unknown counters")
    result = {}
    for key in METRICS:
        value = counters.get(key)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("counters must be nonnegative integer values or None")
        result[key] = {"status": "unavailable" if value is None else "available", "value": value}
    return {"venue_id": venue_id, "source": source,
            "observed_at": observed_at.astimezone(timezone.utc).isoformat(),
            "metrics": result}
