"""Employee withdrawal of a pending attendance-correction proposal.

Pure domain transition. The service must persist the returned request revision and
append-only event atomically under a venue-scoped transaction. Original kiosk
attendance events are never changed by this operation.
"""
from datetime import datetime, timezone


def _identity(value, field):
    if not isinstance(value, str) or not value.strip():
        raise PermissionError(f"trusted {field} required")
    return value.strip()


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def withdraw_attendance_correction(
    *, principal, request, expected_revision, event_id, withdrawn_at
):
    """Withdraw only the caller's still-pending proposal using optimistic revision."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = _identity(getattr(principal, "venue_id", None), "venue identity")
    staff_id = _identity(getattr(principal, "staff_id", None), "employee identity")
    actor_id = _identity(getattr(principal, "actor_id", None), "actor identity")
    if not isinstance(request, dict):
        raise ValueError("attendance correction request required")
    if request.get("venue_id") != venue_id or request.get("staff_id") != staff_id:
        raise PermissionError("correction request is outside employee scope")
    request_id = request.get("request_id")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request identity required")
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    revision = request.get("revision")
    if type(revision) is not int or revision != expected_revision:
        raise ValueError("attendance correction revision conflict")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("withdrawal event id required")
    withdrawn = _utc(withdrawn_at, "withdrawn_at")
    if request.get("status") == "withdrawn":
        if request.get("withdrawal_event_id") == event_id and request.get("withdrawn_at_utc") == withdrawn.isoformat():
            return dict(request), {
                "event_id": event_id, "request_id": request_id,
                "venue_id": venue_id, "staff_id": staff_id, "actor_id": actor_id,
                "action": "attendance_correction_withdrawn",
                "occurred_at_utc": withdrawn.isoformat(),
                "revision": revision,
            }, False
        raise ValueError("attendance correction has already been withdrawn")
    if request.get("status") != "pending_review":
        raise ValueError("only pending attendance corrections may be withdrawn")

    next_revision = revision + 1
    updated = {
        "request_id": request_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "source_event_id": request.get("source_event_id"),
        "status": "withdrawn",
        "revision": next_revision,
        "withdrawal_event_id": event_id,
        "withdrawn_by": actor_id,
        "withdrawn_at_utc": withdrawn.isoformat(),
    }
    if not isinstance(updated["source_event_id"], str) or not updated["source_event_id"].strip():
        raise ValueError("source attendance event identity required")
    event = {
        "event_id": event_id,
        "request_id": request_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "actor_id": actor_id,
        "action": "attendance_correction_withdrawn",
        "occurred_at_utc": withdrawn.isoformat(),
        "revision": next_revision,
    }
    return updated, event, True
