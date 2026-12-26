"""Manager decision for privacy-minimal employee absence requests.

Pure domain transition only. Persistence, HTTP routing, and notifications remain
separate integration work; callers must atomically persist the returned request
and event in a trusted transaction.
"""
from datetime import timezone


def decide_absence_request(*, principal, request, decision, expected_revision,
                           event_id, occurred_at):
    """Approve or reject one pending request with venue/RBAC/revision guards."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")

    venue_id = getattr(principal, "venue_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue scope required")
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("authenticated actor identity required")
    if not isinstance(request, dict):
        raise ValueError("absence request required")
    if request.get("venue_id") != venue_id:
        raise PermissionError("request belongs to another venue")
    if decision not in ("approved", "rejected"):
        raise ValueError("decision must be approved or rejected")
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    if type(request.get("revision")) is not int or request["revision"] != expected_revision:
        raise ValueError("absence request revision conflict")
    if request.get("status") != "pending_review":
        raise ValueError("only pending requests may be decided")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("timezone-aware server timestamp required")

    # Explicit allowlist prevents diagnosis, certificates, notes, or other
    # restricted HR fields on the input record leaking into this projection.
    updated = {
        "request_id": request.get("request_id"),
        "venue_id": venue_id,
        "staff_id": request.get("staff_id"),
        "start_date": request.get("start_date"),
        "end_date": request.get("end_date"),
        "status": decision,
        "revision": expected_revision + 1,
        "decided_by": actor_id,
        "decided_at_utc": occurred_at.astimezone(timezone.utc).isoformat(),
    }
    if not all(isinstance(updated[key], str) and updated[key].strip()
               for key in ("request_id", "staff_id", "start_date", "end_date")):
        raise ValueError("request identity and date interval are required")

    event = {
        "event_id": event_id,
        "request_id": updated["request_id"],
        "venue_id": venue_id,
        "staff_id": updated["staff_id"],
        "action": decision,
        "actor_id": actor_id,
        "occurred_at_utc": updated["decided_at_utc"],
        "revision": updated["revision"],
    }
    return updated, event
