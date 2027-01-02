"""Privacy-minimal employee self-read for absence status and date intervals.

This is a projection only: it neither stores absence records nor decides HR
requests. The authenticated principal supplies venue and employee scope.
"""
from datetime import date

_STATUSES = frozenset({
    "reported", "pending_review", "approved", "rejected", "withdrawn",
})
_FIELDS = (
    "absence_id", "start_date", "end_date", "status",
    "created_at_utc", "revision",
)


def employee_absence_status(*, principal, records, limit=50):
    """Return bounded own-record status; never expose medical or HR-only detail."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100")

    own = []
    for record in records:
        if record.get("venue_id") != venue_id or record.get("staff_id") != staff_id:
            continue
        if record.get("status") not in _STATUSES:
            raise ValueError("unsupported absence status")
        try:
            start_raw, end_raw = record["start_date"], record["end_date"]
            start, end = date.fromisoformat(start_raw), date.fromisoformat(end_raw)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("absence dates must be ISO-8601 calendar dates") from exc
        if start.isoformat() != start_raw or end.isoformat() != end_raw or start > end:
            raise ValueError("absence date interval is invalid")
        projected = {field: record[field] for field in _FIELDS}
        own.append(projected)

    own.sort(key=lambda item: (item["created_at_utc"], item["absence_id"]), reverse=True)
    return {
        "absences": own[:limit],
        "data_scope": "own_absence_status_only",
    }
