"""Privacy-minimal employee self-service read for recurring availability.

This is a domain/storage projection only; it is not an HTTP route. The caller
must supply an authenticated principal whose venue and staff IDs were resolved
by the server. Preferences remain advisory, never shifts or attendance.
"""
from backend.recurring_availability_store import list_preferences

_FIELDS = (
    "preference_id", "weekday", "local_start", "local_end", "timezone_name",
    "starts_on", "ends_on", "label", "status", "revision",
)


def employee_recurring_availability(*, db, principal):
    """Return only the authenticated employee's own venue-scoped preferences."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    employee_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(employee_id, str) or not employee_id.strip():
        raise PermissionError("trusted employee identity required")

    rows = list_preferences(db, venue_id=venue_id, employee_id=employee_id)
    preferences = []
    for row in rows:
        if len(row) != len(_FIELDS):
            raise ValueError("unexpected recurring preference storage row")
        preferences.append(dict(zip(_FIELDS, row)))
    return {
        "venue_id": venue_id,
        "employee_id": employee_id,
        "preferences": preferences,
        "data_scope": "own_recurring_preferences_only",
        "semantics": "advisory_not_shift_or_attendance",
    }
