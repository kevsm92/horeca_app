"""Offline manager order void-rate metric; not a refund or captured revenue."""
from datetime import datetime, timezone

def order_void_kpi(*, principal, events, start, end):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, end)) or end <= start:
        raise ValueError("aware ordered period required")
    if events is None:
        return {"venue_id": venue, "status": "unavailable", "accepted_orders": None, "voided_orders": None, "void_rate_basis_points": None, "is_live": False}
    if not isinstance(events, (list, tuple)):
        raise ValueError("trusted events required")
    accepted, voided = set(), set()
    for event in events:
        if not isinstance(event, dict) or event.get("venue_id") != venue:
            raise ValueError("untrusted venue event")
        when = event.get("occurred_at")
        if not isinstance(when, datetime) or when.tzinfo is None or when.utcoffset() is None:
            raise ValueError("aware event timestamp required")
        order, kind = event.get("order_id"), event.get("kind")
        if not isinstance(order, str) or not order.strip() or kind not in ("accepted", "voided"):
            raise ValueError("invalid event")
        if start.astimezone(timezone.utc) <= when.astimezone(timezone.utc) < end.astimezone(timezone.utc):
            (accepted if kind == "accepted" else voided).add(order)
    count = len(accepted & voided)
    return {"venue_id": venue, "status": "available", "accepted_orders": len(accepted), "voided_orders": count,
            "void_rate_basis_points": count * 10000 // len(accepted) if accepted else None, "is_live": False}
