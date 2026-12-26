"""Employee-proposed attendance corrections; immutable source events remain untouched.

This is a pure domain policy. A service must persist request + audit event atomically,
resolve identity from its authenticated session, and enforce venue-scoped uniqueness.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

REASON_CODES = frozenset({
    "MISSED_PUNCH", "TIME_CAPTURE_ERROR", "BREAK_CAPTURE_ERROR", "OTHER_RECORD_ERROR"
})
EVENT_TYPES = frozenset({"clock_in", "clock_out", "break_start", "break_end"})


@dataclass(frozen=True)
class AttendanceCorrectionRequest:
    request_id: str
    venue_id: str
    staff_id: str
    source_event_id: str
    source_event_type: str
    proposed_occurred_at: datetime
    reason_code: str
    submitted_at: datetime
    status: str = "pending_review"
    revision: int = 1


def _required(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} required")
    return value.strip()


def _instant(value, label):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{label} must be timezone-aware")
    return value.astimezone(timezone.utc)


def submit_attendance_correction(*, principal, source_event, request_id,
                                 proposed_occurred_at, reason_code, submitted_at):
    """Create a pending proposal after verifying employee ownership of immutable event."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = _required(getattr(principal, "venue_id", None), "trusted venue identity")
    staff_id = _required(getattr(principal, "staff_id", None), "trusted employee identity")
    actor_id = _required(getattr(principal, "actor_id", None), "trusted actor identity")
    if not isinstance(source_event, dict):
        raise ValueError("source attendance event required")
    if source_event.get("venue_id") != venue_id or source_event.get("staff_id") != staff_id:
        raise PermissionError("attendance event is outside employee scope")
    event_id = _required(source_event.get("event_id"), "source event id")
    event_type = source_event.get("event_type")
    if event_type not in EVENT_TYPES:
        raise ValueError("unsupported attendance event type")
    if not isinstance(reason_code, str) or reason_code not in REASON_CODES:
        raise ValueError("unsupported correction reason code")
    request_id = _required(request_id, "request id")
    proposed = _instant(proposed_occurred_at, "proposed timestamp")
    submitted = _instant(submitted_at, "submission timestamp")
    # Corrections may legitimately propose an earlier event time; no automatic backdating
    # of the source record occurs. Submission time is independently server supplied.
    request = AttendanceCorrectionRequest(
        request_id=request_id, venue_id=venue_id, staff_id=staff_id,
        source_event_id=event_id, source_event_type=event_type,
        proposed_occurred_at=proposed, reason_code=reason_code,
        submitted_at=submitted,
    )
    audit_event = {
        "event_id": f"{request_id}:submitted",
        "request_id": request_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "actor_id": actor_id,
        "action": "attendance_correction_submitted",
        "occurred_at": submitted.isoformat(),
        "revision": 1,
    }
    return request, audit_event
