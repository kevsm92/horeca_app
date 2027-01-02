"""Employee appeal of a rejected absence request; pure, privacy-minimal policy.

The appeal is a separate record. It never rewrites the original decision or
accepts medical narratives, attachments, diagnoses, or payroll instructions.
Persistence must atomically store the appeal and attributed event.
"""
from datetime import timezone

APPEAL_REASONS = frozenset({"DATE_RANGE_ERROR", "PROCESS_CLARIFICATION", "DECISION_REVIEW"})


def submit_absence_appeal(*, principal, request, appeal_id, event_id,
                          expected_request_revision, reason_code, occurred_at):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not all(isinstance(value, str) and value.strip()
               for value in (venue_id, staff_id, actor_id)):
        raise PermissionError("trusted employee identity required")
    if not isinstance(request, dict) or request.get("venue_id") != venue_id:
        raise PermissionError("absence request belongs to another venue")
    if request.get("staff_id") != staff_id:
        raise PermissionError("employees may appeal only their own request")
    request_id = request.get("request_id")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("absence request identity required")
    if request.get("status") != "rejected":
        raise ValueError("only rejected absence requests may be appealed")
    revision = request.get("revision")
    if (type(expected_request_revision) is not int or expected_request_revision < 1
            or type(revision) is not int or revision != expected_request_revision):
        raise ValueError("absence request revision conflict")
    if request.get("appeal_id"):
        raise ValueError("absence request already has an appeal")
    for value, name in ((appeal_id, "appeal id"), (event_id, "event id")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} required")
    if not isinstance(reason_code, str) or reason_code not in APPEAL_REASONS:
        raise ValueError("unsupported appeal reason code")
    if (not hasattr(occurred_at, "tzinfo") or occurred_at.tzinfo is None
            or occurred_at.utcoffset() is None):
        raise ValueError("timezone-aware server timestamp required")

    occurred = occurred_at.astimezone(timezone.utc).isoformat()
    appeal = {
        "appeal_id": appeal_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "request_id": request_id,
        "rejected_request_revision": revision,
        "reason_code": reason_code,
        "status": "pending_review",
        "created_at_utc": occurred,
        "revision": 1,
    }
    event = {
        "event_id": event_id,
        "appeal_id": appeal_id,
        "request_id": request_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "action": "appeal_submitted",
        "actor_id": actor_id,
        "occurred_at_utc": occurred,
        "revision": 1,
    }
    return appeal, event
