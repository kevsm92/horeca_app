"""Non-destructive preview for workforce query-ledger retention.
No database connection or deletion occurs; trusted callers supply metadata.
"""
from datetime import datetime


def preview_query_ledger_retention(rows, *, venue_id, cutoff, legal_hold_ids):
    """Return counts only for one venue; never return row or actor identifiers."""
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("trusted venue_id required")
    if not isinstance(cutoff, datetime) or cutoff.tzinfo is None or cutoff.utcoffset() is None:
        raise ValueError("timezone-aware cutoff required")
    if not isinstance(legal_hold_ids, (set, frozenset)):
        raise ValueError("hold identifiers must be a set")
    counts = {"eligible": 0, "held": 0, "not_expired": 0, "invalid": 0}
    for row in rows:
        if not isinstance(row, dict):
            counts["invalid"] += 1
            continue
        if row.get("venue_id") != venue_id:
            continue
        try:
            expiry = row.get("expires_at")
            parsed = datetime.fromisoformat(expiry) if isinstance(expiry, str) else None
            if parsed is None or parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("aware expiry required")
            if parsed >= cutoff:
                counts["not_expired"] += 1
            elif row.get("id") in legal_hold_ids:
                counts["held"] += 1
            else:
                counts["eligible"] += 1
        except (TypeError, ValueError):
            counts["invalid"] += 1
    return {"venue_id": venue_id, "cutoff": cutoff.isoformat(),
            "counts": counts, "destructive": False}
