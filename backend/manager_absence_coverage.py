"""Manager-only, privacy-minimal absence coverage projection.

Returns date intervals and workflow state needed for roster coverage. It
intentionally excludes absence category, notes, diagnosis and attachments.
"""
from datetime import date

_ALLOWED_STATUSES = frozenset({
    "reported", "pending_review", "approved", "rejected", "withdrawn",
})


def manager_absence_coverage(*, principal, records, start_date, end_date, limit=100):
    """Project overlapping venue absences for an authorized manager/owner."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue_id = getattr(principal, "venue_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue scope required")
    try:
        start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    except (TypeError, ValueError) as exc:
        raise ValueError("coverage dates must be ISO-8601 calendar dates") from exc
    if start.isoformat() != start_date or end.isoformat() != end_date or start > end:
        raise ValueError("coverage date interval is invalid")
    if (end - start).days > 30:
        raise ValueError("coverage window cannot exceed 31 calendar days")
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("limit must be an integer between 1 and 500")

    rows = []
    for record in records:
        if record.get("venue_id") != venue_id:
            continue
        if record.get("status") not in _ALLOWED_STATUSES:
            raise ValueError("unsupported absence status")
        try:
            raw_start, raw_end = record["start_date"], record["end_date"]
            item_start, item_end = date.fromisoformat(raw_start), date.fromisoformat(raw_end)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("absence dates must be ISO-8601 calendar dates") from exc
        if (item_start.isoformat() != raw_start or item_end.isoformat() != raw_end
                or item_start > item_end):
            raise ValueError("absence date interval is invalid")
        if item_end < start or item_start > end:
            continue
        staff_id = record.get("staff_id")
        absence_id = record.get("absence_id")
        if not isinstance(staff_id, str) or not staff_id.strip():
            raise ValueError("absence staff identity is required")
        if not isinstance(absence_id, str) or not absence_id.strip():
            raise ValueError("absence identity is required")
        rows.append({
            "absence_id": absence_id,
            "staff_id": staff_id,
            "start_date": raw_start,
            "end_date": raw_end,
            "status": record["status"],
            "revision": record.get("revision"),
        })
    rows.sort(key=lambda row: (row["start_date"], row["staff_id"], row["absence_id"]))
    return {
        "absences": rows[:limit],
        "window": {"start_date": start.isoformat(), "end_date": end.isoformat()},
        "data_scope": "manager_venue_absence_coverage_no_health_detail",
    }
