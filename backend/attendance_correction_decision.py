"""Manager review of employee-proposed attendance corrections.

Pure domain transition: callers must atomically persist the revised request,
append-only decision event, and (only on approval) separate adjustment.
The original kiosk attendance event is never modified.
"""
from datetime import datetime, timezone


def decide_attendance_correction(*, principal, request, source_event, decision,
                                 expected_revision, event_id, occurred_at):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue_id = getattr(principal, "venue_id", None)
    actor_id = getattr(principal, "actor_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue scope required")
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("authenticated actor identity required")
    if not isinstance(request, dict) or not isinstance(source_event, dict):
        raise ValueError("correction request and source event required")
    if request.get("venue_id") != venue_id or source_event.get("venue_id") != venue_id:
        raise PermissionError("correction is outside manager venue scope")
    request_staff = request.get("staff_id")
    if not isinstance(request_staff, str) or not request_staff.strip():
        raise ValueError("request employee identity required")
    if source_event.get("staff_id") != request_staff:
        raise ValueError("source event employee does not match request")
    if isinstance(staff_id, str) and staff_id == request_staff:
        raise PermissionError("employees cannot approve their own attendance correction")
    if request.get("source_event_id") != source_event.get("event_id"):
        raise ValueError("source event does not match correction request")
    if decision not in ("approved", "rejected"):
        raise ValueError("decision must be approved or rejected")
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    if type(request.get("revision")) is not int or request["revision"] != expected_revision:
        raise ValueError("correction request revision conflict")
    if request.get("status") != "pending_review":
        raise ValueError("only pending corrections may be decided")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("decision event id required")
    if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("timezone-aware server timestamp required")
    proposed = request.get("proposed_occurred_at")
    if not isinstance(proposed, datetime) or proposed.tzinfo is None or proposed.utcoffset() is None:
        raise ValueError("proposed timestamp must be timezone-aware")
    if source_event.get("event_type") not in ("clock_in", "clock_out", "break_start", "break_end"):
        raise ValueError("unsupported source attendance event type")

    decided_at = occurred_at.astimezone(timezone.utc).isoformat()
    updated = {
        "request_id": request.get("request_id"),
        "venue_id": venue_id,
        "staff_id": request_staff,
        "source_event_id": source_event["event_id"],
        "status": decision,
        "revision": expected_revision + 1,
        "decided_by": actor_id,
        "decided_at_utc": decided_at,
    }
    if not isinstance(updated["request_id"], str) or not updated["request_id"].strip():
        raise ValueError("correction request identity required")
    event = {
        "event_id": event_id,
        "request_id": updated["request_id"],
        "venue_id": venue_id,
        "staff_id": request_staff,
        "action": decision,
        "actor_id": actor_id,
        "occurred_at_utc": decided_at,
        "revision": updated["revision"],
    }
    adjustment = None
    if decision == "approved":
        adjustment = {
            "adjustment_id": f"{updated['request_id']}:r{updated['revision']}",
            "venue_id": venue_id,
            "staff_id": request_staff,
            "source_event_id": source_event["event_id"],
            "proposed_occurred_at_utc": proposed.astimezone(timezone.utc).isoformat(),
            "approved_by": actor_id,
            "approved_at_utc": decided_at,
        }
    return updated, event, adjustment
