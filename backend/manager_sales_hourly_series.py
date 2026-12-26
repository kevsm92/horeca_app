"""Offline manager-only hourly captured/refunded mock settlement series."""
from datetime import datetime, timedelta, timezone

def captured_sales_hourly_series(*, principal, settlements, start, end, as_of):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authentication required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    for instant in (start, end, as_of):
        if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("aware timestamps required")
    first, last, now = (x.astimezone(timezone.utc) for x in (start, end, as_of))
    if any((first.minute, first.second, first.microsecond, last.minute, last.second, last.microsecond)):
        raise ValueError("UTC hour-aligned bounds required")
    hours = int((last - first).total_seconds() // 3600)
    if not 1 <= hours <= 168 or first + timedelta(hours=hours) != last or last > now + timedelta(hours=1):
        raise ValueError("invalid 1..168-hour range")
    buckets = [{"hour_start_utc": (first + timedelta(hours=i)).isoformat(),
                "net_captured_cents": None if settlements is None else 0,
                "captures": None if settlements is None else 0,
                "refunds": None if settlements is None else 0} for i in range(hours)]
    if settlements is not None:
        seen = set()
        for event in settlements:
            if not isinstance(event, dict):
                raise ValueError("invalid settlement event")
            if event.get("venue_id") != venue:
                continue
            eid, state, cents, stamp = (event.get(k) for k in ("id", "state", "amount_cents", "occurred_at"))
            if not isinstance(eid, str) or not eid.strip() or eid in seen:
                raise ValueError("invalid or duplicate settlement ID")
            seen.add(eid)
            if state not in ("captured", "refunded") or type(cents) is not int or cents < 0:
                raise ValueError("invalid final settlement")
            if not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
                raise ValueError("aware settlement time required")
            occurred = stamp.astimezone(timezone.utc)
            if occurred > now:
                raise ValueError("future settlement")
            if first <= occurred < last:
                bucket = buckets[int((occurred - first).total_seconds() // 3600)]
                bucket["net_captured_cents"] += cents if state == "captured" else -cents
                bucket["captures" if state == "captured" else "refunds"] += 1
    return {"venue_id": venue, "source": "not_connected" if settlements is None else "trusted_mock_settlements",
            "status": "unavailable" if settlements is None else "available", "currency": "EUR",
            "is_live": False, "as_of_utc": now.isoformat(), "hours": buckets}
