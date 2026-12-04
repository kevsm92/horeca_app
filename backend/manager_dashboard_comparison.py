"""Offline manager-only count deltas; missing source is never zero or live."""
from datetime import datetime

COUNT_KEYS = ("scheduled_staff", "clocked_in_staff", "accepted_orders", "open_tickets", "occupied_tables", "upcoming_reservations", "seated_reservations")

def compare_counts(*, principal, current, previous):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    stamps = []
    for snap in (current, previous):
        if not isinstance(snap, dict) or snap.get("venue_id") != venue or snap.get("source") != "offline_trusted_snapshots" or snap.get("is_live") is not False:
            raise ValueError("untrusted snapshot")
        try:
            stamp = datetime.fromisoformat(snap["as_of_utc"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("invalid timestamp") from None
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("aware timestamp required")
        stamps.append(stamp)
        if not isinstance(snap.get("metrics"), dict) or not set(COUNT_KEYS) <= set(snap["metrics"]):
            raise ValueError("missing metrics")
    if stamps[0] <= stamps[1]:
        raise ValueError("current must be later")
    comparison = {}
    for key in COUNT_KEYS:
        pair = (current["metrics"][key], previous["metrics"][key])
        for item in pair:
            if not isinstance(item, dict) or item.get("status") not in ("available", "unavailable"):
                raise ValueError("invalid status")
            value = item.get("value")
            if item["status"] == "available" and (type(value) is not int or value < 0):
                raise ValueError("invalid count")
            if item["status"] == "unavailable" and value is not None:
                raise ValueError("unavailable must be null")
        comparison[key] = ({"status": "unavailable", "delta": None} if any(x["status"] == "unavailable" for x in pair)
                           else {"status": "available", "delta": pair[0]["value"] - pair[1]["value"]})
    return {"venue_id": venue, "is_live": False, "current_as_of": current["as_of_utc"], "previous_as_of": previous["as_of_utc"], "comparison": comparison}
