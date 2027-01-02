"""Offline manager KPI contract. Trusted venue-scoped readings only; no live claims."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

METRICS = frozenset({"clocked_in_staff", "scheduled_shifts", "accepted_orders", "open_tickets", "occupied_tables", "captured_sales_cents"})

@dataclass(frozen=True)
class Reading:
    metric: str
    value: Optional[int]
    observed_at: Optional[datetime]
    source: str
    verified: bool = False

def build_snapshot(venue_id: str, now: datetime, readings: list[Reading]) -> dict:
    """Caller MUST authenticate, authorize manager, and derive venue_id from session."""
    if not venue_id or not venue_id.strip():
        raise ValueError("authenticated venue required")
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("timezone-aware now required")
    seen = set()
    result = {}
    for r in readings:
        if r.metric not in METRICS or r.metric in seen:
            raise ValueError("unknown or duplicate metric")
        seen.add(r.metric)
        if r.value is not None and (type(r.value) is not int or r.value < 0):
            raise ValueError("nonnegative integer required")
        if r.observed_at is not None and (r.observed_at.tzinfo is None or r.observed_at.utcoffset() is None or r.observed_at > now):
            raise ValueError("invalid observation timestamp")
        if r.verified and (r.value is None or r.observed_at is None or not r.source.strip()):
            raise ValueError("verified reading requires value, timestamp, source")
        result[r.metric] = {"status": "available" if r.verified else "unavailable",
                            "value": r.value if r.verified else None,
                            "observed_at": r.observed_at.isoformat() if r.verified else None,
                            "source": r.source if r.verified else None}
    for metric in METRICS - seen:
        result[metric] = {"status": "unavailable", "value": None, "observed_at": None, "source": None}
    return {"venue_id": venue_id, "generated_at": now.isoformat(), "metrics": result,
            "synthetic_only": True}
