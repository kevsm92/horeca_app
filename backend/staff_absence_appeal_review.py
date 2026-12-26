"""Manager review of an employee absence appeal; pure, privacy-minimal policy.

This is not persistence or an HTTP route. The caller must supply a trusted,
venue-scoped manager principal and a server timestamp. Review is separate
from the original absence decision and never triggers payroll or discipline.
"""
from datetime import timezone

APPEAL_DECISIONS = frozenset({"uphold_rejection", "reopen_for_reassessment"})


def review_absence_appeal(*, principal, appeal, request, review_id, event_id,
                          expected_appeal_revision, decision_code, occurred_at):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not all(isinstance(v, str) and v.strip() for v in (venue_id, actor_id)):
        raise PermissionError("trusted manager identity required")
    if not getattr(principal, "can_review_absence_appeals", False):
        raise PermissionError("absence appeal review permission required")
    if not isinstance(appeal, dict) or appeal.get("venue_id") != venue_id:
        raise PermissionError("appeal belongs to another venue")
    if not isinstance(request, dict) or request.get("venue_id") != venue_id:
        raise PermissionError("absence request belongs to another venue")
    if appeal.get("request_id") != request.get("request_id"):
        raise ValueError("appeal/request mismatch")
    if appeal.get("staff_id") != request.get("staff_id"):
        raise ValueError("appeal employee mismatch")
    if actor_id == appeal.get("staff_id"):
        raise PermissionError("employee cannot review own appeal")
    if actor_id == request.get("decision_actor_id"):
        raise PermissionError("original decision-maker cannot review appeal")
    if appeal.get("status") != "pending_review":
        raise ValueError("only pending appeals can be reviewed")
    revision = appeal.get("revision")
    if (type(expected_appeal_revision) is not int or expected_appeal_revision < 1
            or type(revision) is not int or revision != expected_appeal_revision):
        raise ValueError("appeal revision conflict")
    if decision_code not in APPEAL_DECISIONS:
        raise ValueError("unsupported appeal decision")
    for value, name in ((review_id, "review id"), (event_id, "event id")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} required")
    if (not hasattr(occurred_at, "tzinfo") or occurred_at.tzinfo is None
            or occurred_at.utcoffset() is None):
        raise ValueError("timezone-aware server timestamp required")

    stamp = occurred_at.astimezone(timezone.utc).isoformat()
    status = "rejected" if decision_code == "uphold_rejection" else "reassessment_required"
    review = {
        "review_id": review_id, "venue_id": venue_id,
        "appeal_id": appeal["appeal_id"], "request_id": request["request_id"],
        "staff_id": appeal["staff_id"], "decision_code": decision_code,
        "status": status, "reviewer_id": actor_id,
        "reviewed_at_utc": stamp, "appeal_revision": revision, "revision": 1,
    }
    event = {
        "event_id": event_id, "venue_id": venue_id,
        "appeal_id": appeal["appeal_id"], "request_id": request["request_id"],
        "actor_id": actor_id, "action": "appeal_reviewed",
        "decision_code": decision_code, "occurred_at_utc": stamp, "revision": 1,
    }
    return review, event
