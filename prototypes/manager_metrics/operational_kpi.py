"""Offline synthetic-safe manager KPI aggregation; not an HTTP endpoint."""
from datetime import datetime

def manager_order_snapshot(*, actor_role, actor_venue, orders, as_of):
    """Count accepted orders without treating order value as captured revenue."""
    if actor_role not in {"manager", "owner"} or not actor_venue:
        raise PermissionError("manager venue authorization required")
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone aware")
    if orders is None:
        return {"source": "unavailable", "as_of": as_of.isoformat(),
                "accepted_orders": None, "accepted_order_value_cents": None,
                "captured_revenue_cents": None}
    accepted = []
    for order in orders:
        if not isinstance(order, dict) or not isinstance(order.get("venue_id"), str):
            raise ValueError("invalid order record")
        if order["venue_id"] != actor_venue:
            continue
        if order.get("status") == "accepted":
            cents = order.get("total_cents")
            if type(cents) is not int or cents < 0:
                raise ValueError("invalid accepted order total")
            accepted.append(cents)
    return {"source": "synthetic_records", "as_of": as_of.isoformat(),
            "accepted_orders": len(accepted),
            "accepted_order_value_cents": sum(accepted),
            "captured_revenue_cents": None}
