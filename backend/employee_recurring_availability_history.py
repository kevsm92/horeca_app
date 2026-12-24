"""Privacy-minimal self-service revision history for one employee preference.

Domain projection only; callers must authenticate and supply server-derived
venue/staff identity. History records provenance but exposes no unrelated HR
or roster data. Preferences remain advisory, never shifts or attendance.
"""


def employee_recurring_availability_history(*, db, principal, preference_id,
                                             limit=50):
    """Return a bounded chronological audit timeline for the employee's own preference."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    employee_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(employee_id, str) or not employee_id.strip():
        raise PermissionError("trusted employee identity required")
    if not isinstance(preference_id, str) or not preference_id.strip():
        raise ValueError("preference_id required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100")

    rows = db.execute(
        """SELECT actor_id, action, previous_revision, revision, recorded_at_utc
           FROM staff_weekly_availability_audit
           WHERE venue_id=? AND employee_id=? AND preference_id=?
           ORDER BY revision ASC, recorded_at_utc ASC, event_id ASC
           LIMIT ?""",
        (venue_id, employee_id, preference_id, limit),
    ).fetchall()
    fields = ("actor_id", "action", "previous_revision", "revision",
              "recorded_at_utc")
    if any(len(row) != len(fields) for row in rows):
        raise ValueError("unexpected availability audit storage row")
    return {
        "venue_id": venue_id,
        "employee_id": employee_id,
        "preference_id": preference_id,
        "events": [dict(zip(fields, row)) for row in rows],
        "data_scope": "own_preference_audit_only",
        "semantics": "advisory_not_shift_or_attendance",
    }
