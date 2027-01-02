"""Privacy-minimal employee self-service read for availability correction requests.

The projection is deliberately read-only and employee-scoped. An approved
request records a manager decision; it does not apply a preference revision.
"""

_FIELDS = (
    "request_id", "preference_id", "requested_local_start", "requested_local_end",
    "reason", "base_revision", "status", "created_at_utc", "reviewed_at_utc",
    "review_note",
)


def employee_availability_correction_requests(*, db, principal, limit=50):
    """Return a bounded newest-first list of the authenticated employee's requests."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    employee_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(employee_id, str) or not employee_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100")

    rows = db.execute(
        """SELECT request_id, preference_id, requested_local_start,
                  requested_local_end, reason, base_revision, status,
                  created_at_utc, reviewed_at_utc, review_note
           FROM staff_weekly_availability_correction_request
           WHERE venue_id=? AND employee_id=?
           ORDER BY created_at_utc DESC, request_id DESC
           LIMIT ?""",
        (venue_id, employee_id, limit),
    ).fetchall()
    if any(len(row) != len(_FIELDS) for row in rows):
        raise ValueError("unexpected availability correction storage row")
    return {
        "requests": [dict(zip(_FIELDS, row)) for row in rows],
        "data_scope": "own_availability_correction_requests_only",
        "semantics": "manager_decision_does_not_apply_preference",
    }
