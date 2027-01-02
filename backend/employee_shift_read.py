"""Read-only self-service projection of an employee's scheduled shifts.

This is a domain boundary, not an HTTP route. The caller must pass a trusted
authenticated principal and trusted published-roster records. Scheduled shifts
are never evidence of attendance or a clock-in.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def employee_shift_read(*, principal, shifts, start_at, end_at, generated_at,
                        display_timezone="Europe/Brussels", limit=100):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("limit must be an integer from 1 to 200")
    start = _utc(start_at, "start_at")
    end = _utc(end_at, "end_at")
    generated = _utc(generated_at, "generated_at")
    if end <= start or (end - start).total_seconds() > 93 * 86400:
        raise ValueError("shift window must be positive and at most 93 days")
    zone = ZoneInfo(display_timezone)

    result = []
    seen = set()
    for shift in shifts:
        if shift.get("venue_id") != venue_id or shift.get("staff_id") != staff_id:
            continue
        shift_id = shift.get("id")
        if not isinstance(shift_id, str) or not shift_id.strip() or shift_id in seen:
            raise ValueError("missing or duplicate own shift id")
        seen.add(shift_id)
        begins = _utc(shift.get("start_utc"), "start_utc")
        finishes = _utc(shift.get("end_utc"), "end_utc")
        if finishes <= begins:
            raise ValueError("shift end must follow start")
        if begins >= end or finishes <= start:
            continue
        station = shift.get("station")
        status = shift.get("status")
        # Self-service exposes published roster entries only.
        if status != "published":
            continue
        if not isinstance(station, str) or not station.strip():
            raise ValueError("shift station is required")
        if not isinstance(status, str) or not status.strip():
            raise ValueError("shift status is required")
        result.append({
            "shift_id": shift_id,
            "station": station,
            "starts_at": begins.astimezone(zone).isoformat(),
            "ends_at": finishes.astimezone(zone).isoformat(),
            "status": status,
            "attendance": "unknown",
        })
    result.sort(key=lambda item: (item["starts_at"], item["shift_id"]))
    return {
        "shifts": result[:limit],
        "count": min(len(result), limit),
        "window": {"start_at": start.isoformat(), "end_at": end.isoformat()},
        "generated_at": generated.isoformat(),
        "display_timezone": display_timezone,
        "data_scope": "own_scheduled_shifts_only",
        "attendance_semantics": "unknown; schedule does not prove presence",
    }
