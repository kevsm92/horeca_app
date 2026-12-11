"""Privacy-minimal employee self-service projection; domain-only, no HTTP exposure."""
from datetime import datetime, timezone

PROFILE_FIELDS = frozenset({"staff_id", "display_name", "position", "station_ids", "employment_status"})
SHIFT_FIELDS = frozenset({"shift_id", "starts_at", "ends_at", "station_id", "status"})
ATTENDANCE_FIELDS = frozenset({"event_id", "event_type", "occurred_at", "timezone"})
AVAILABILITY_FIELDS = frozenset({"request_id", "starts_at", "ends_at", "status", "revision"})


def _project(record, fields):
    return {key: record[key] for key in fields if key in record}


def _instant(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def employee_self_service(*, principal, venue_id, staff_id, profile,
                          shifts, attendance_events, availability_requests,
                          generated_at):
    """Return only the authenticated employee's own operational records.

    Upcoming shifts are strictly future relative to the server-generated
    snapshot time, sorted by absolute instant (not local wall-clock text).
    Callers must pass server-derived principal/scope and venue-filtered records.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not venue_id or venue_id != getattr(principal, "venue_id", None):
        raise PermissionError("venue scope mismatch")
    if not staff_id or staff_id != getattr(principal, "staff_id", None):
        raise PermissionError("self-service identity mismatch")
    if not isinstance(generated_at, datetime) or generated_at.tzinfo is None or generated_at.utcoffset() is None:
        raise ValueError("generated_at must be timezone-aware")
    snapshot_time = generated_at.astimezone(timezone.utc)

    def owned(record):
        return record.get("venue_id") == venue_id and record.get("staff_id") == staff_id

    if not owned(profile):
        raise PermissionError("profile scope mismatch")

    upcoming = []
    for record in shifts:
        if not owned(record):
            continue
        starts = _instant(record.get("starts_at"), "shift starts_at")
        _instant(record.get("ends_at"), "shift ends_at")
        if starts > snapshot_time:
            projected = _project(record, SHIFT_FIELDS)
            upcoming.append((starts, projected))
    upcoming.sort(key=lambda item: (item[0], item[1].get("shift_id", "")))

    def collect(records, fields):
        return [_project(record, fields) for record in records if owned(record)]

    return {
        "venue_id": venue_id,
        "staff": _project(profile, PROFILE_FIELDS),
        "upcoming_shifts": [item[1] for item in upcoming],
        "attendance_events": collect(attendance_events, ATTENDANCE_FIELDS),
        "availability_requests": collect(availability_requests, AVAILABILITY_FIELDS),
        "generated_at": snapshot_time.isoformat(),
        "data_scope": "own_records_only",
    }
