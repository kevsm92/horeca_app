"""Employee self-service read model for their own availability requests.

This is a domain boundary, not an HTTP route. The caller must pass a trusted
authenticated principal; venue and employee scope are never accepted as input.
Availability preferences are scheduling inputs, not attendance or leave.
"""
import sqlite3


def list_own_availability_requests(*, db: sqlite3.Connection, principal, limit: int = 50):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")

    rows = db.execute(
        """SELECT request_id, kind, effective_from, effective_until, weekday,
                  local_start, local_end, timezone, status, revision,
                  created_at_utc, updated_at_utc
           FROM staff_availability_request
           WHERE venue_id=? AND staff_member_id=?
           ORDER BY created_at_utc DESC, request_id DESC
           LIMIT ?""",
        (venue_id, staff_id, limit),
    ).fetchall()
    fields = (
        "request_id", "kind", "effective_from", "effective_until", "weekday",
        "local_start", "local_end", "timezone", "status", "revision",
        "created_at_utc", "updated_at_utc",
    )
    return {
        "items": [dict(zip(fields, row)) for row in rows],
        "count": len(rows),
        "limit": limit,
        "scope": "own_availability_requests",
        "data_semantics": "employee scheduling preferences; not attendance, leave, or approved roster",
    }
