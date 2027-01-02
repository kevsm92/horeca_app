"""Employee acknowledgement of receipt of one published shift revision.

This is a domain-only decision record, not a route or persistence adapter.
Acknowledgement confirms visibility/receipt only; it is not acceptance of a
contract change, agreement to work, attendance, or a clock-in event.
"""
from datetime import timezone


def acknowledge_shift(*, shift, principal, acknowledgement_id, event_id,
                      expected_publication_revision, acknowledged_at):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not venue_id or venue_id != shift.get("venue_id"):
        raise PermissionError("venue scope mismatch")
    if not staff_id or staff_id != shift.get("staff_id"):
        raise PermissionError("employees may acknowledge only their own shifts")
    if not actor_id:
        raise PermissionError("authenticated actor identity required")
    if shift.get("status") != "published":
        raise ValueError("only a published shift may be acknowledged")
    revision = shift.get("publication_revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("invalid publication revision")
    if (isinstance(expected_publication_revision, bool)
            or not isinstance(expected_publication_revision, int)
            or expected_publication_revision < 1):
        raise ValueError("expected publication revision must be a positive integer")
    if expected_publication_revision != revision:
        raise RuntimeError("published shift revision conflict")
    for value, field in ((acknowledgement_id, "acknowledgement_id"),
                         (event_id, "event_id")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} required")
    if (acknowledged_at.tzinfo is None
            or acknowledged_at.utcoffset() is None):
        raise ValueError("timezone-aware server timestamp required")

    occurred_at = acknowledged_at.astimezone(timezone.utc).isoformat()
    acknowledgement = {
        "acknowledgement_id": acknowledgement_id,
        "event_id": event_id,
        "venue_id": venue_id,
        "staff_id": staff_id,
        "shift_id": shift["id"],
        "publication_revision": revision,
        "acknowledged_at": occurred_at,
        "meaning": "receipt_only_not_shift_acceptance",
    }
    event = {
        "event_id": event_id,
        "event_type": "employee.shift.receipt_acknowledged",
        "venue_id": venue_id,
        "staff_id": staff_id,
        "shift_id": shift["id"],
        "publication_revision": revision,
        "actor_id": actor_id,
        "occurred_at": occurred_at,
        "meaning": "receipt_only_not_shift_acceptance",
    }
    return acknowledgement, event
