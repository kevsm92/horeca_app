"""Employee-scoped overlap lookup for active absence requests.

This is a read-only domain projection. It does not reject, approve, or alter
requests; a caller may use matches to warn the employee and route ambiguity
to an authorized manager. Medical and free-text fields are never projected.
"""
from datetime import date

_ACTIVE = frozenset({"pending_review", "reported", "approved"})


def find_overlapping_absence_requests(*, principal, start_date, end_date,
                                      requests, exclude_request_id=None):
    """Return sanitized active same-employee requests with inclusive date overlap."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not all(isinstance(value, str) and value.strip()
               for value in (venue_id, staff_id)):
        raise PermissionError("trusted employee identity required")
    try:
        start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    except (TypeError, ValueError) as exc:
        raise ValueError("absence dates must be ISO-8601 calendar dates") from exc
    if start.isoformat() != start_date or end.isoformat() != end_date or start > end:
        raise ValueError("absence date interval is invalid")

    matches = []
    for item in requests:
        if item.get("venue_id") != venue_id or item.get("staff_id") != staff_id:
            continue
        if item.get("request_id") == exclude_request_id or item.get("status") not in _ACTIVE:
            continue
        try:
            existing_start = date.fromisoformat(item["start_date"])
            existing_end = date.fromisoformat(item["end_date"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("stored absence dates are invalid") from exc
        if (existing_start.isoformat() != item["start_date"]
                or existing_end.isoformat() != item["end_date"]
                or existing_start > existing_end):
            raise ValueError("stored absence interval is invalid")
        if start <= existing_end and existing_start <= end:
            request_id = item.get("request_id")
            if not isinstance(request_id, str) or not request_id.strip():
                raise ValueError("stored absence request identity is invalid")
            matches.append({
                "request_id": request_id,
                "start_date": existing_start.isoformat(),
                "end_date": existing_end.isoformat(),
                "status": item["status"],
            })
    matches.sort(key=lambda row: (row["start_date"], row["end_date"], row["request_id"]))
    return matches
