"""Privacy-minimal employee self-service projection; domain-only, no HTTP exposure."""
from datetime import datetime, timezone

PROFILE_FIELDS = frozenset({"staff_id", "display_name", "position", "station_ids", "employment_status"})
SHIFT_FIELDS = frozenset({"shift_id", "starts_at", "ends_at", "station_id", "status"})
ATTENDANCE_FIELDS = frozenset({"event_id", "event_type", "occurred_at", "timezone"})
AVAILABILITY_FIELDS = frozenset({"request_id", "starts_at", "ends_at", "status", "revision"})


def _project(record, fields):
    return {key: record[key] for key in fields if key in record}


def employee_self_service(*, principal, venue_id, staff_id, profile,
                          shifts, attendance_events, availability_requests,
                          generated_at):
    """Return only the authenticated employee's own operational records.

    Callers must pass server-derived principal/scope and already venue-filtered
    records. The function independently rejects cross-venue and cross-person
    records; it never includes HR/payroll/absence-detail or other-worker data.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not venue_id or venue_id != getattr(principal, "venue_id", None):
        raise PermissionError("venue scope mismatch")
    if not staff_id or staff_id != getattr(principal, "staff_id", None):
        raise PermissionError("self-service identity mismatch")
    if not isinstance(generated_at, datetime) or generated_at.tzinfo is None or generated_at.utcoffset() is None:
        raise ValueError("generated_at must be timezone-aware")

    def owned(record):
        return record.get("venue_id") == venue_id and record.get("staff_id") == staff_id

    if not owned(profile):
        raise PermissionError("profile scope mismatch")

    def collect(records, fields):
        result = []
        for record in records:
            if owned(record):
                result.append(_project(record, fields))
        return result

    return {
        "venue_id": venue_id,
        "staff": _project(profile, PROFILE_FIELDS),
        "upcoming_shifts": collect(shifts, SHIFT_FIELDS),
        "attendance_events": collect(attendance_events, ATTENDANCE_FIELDS),
        "availability_requests": collect(availability_requests, AVAILABILITY_FIELDS),
        "generated_at": generated_at.astimezone(timezone.utc).isoformat(),
        "data_scope": "own_records_only",
    }
