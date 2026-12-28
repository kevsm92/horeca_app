"""Read-only manager inbox for accepted shift-swap offers awaiting review.

Offline SQLite projection only. The caller must provide a trusted principal;
this module does not mutate offers, roster assignments, attendance, or notify staff.
"""
import json
from datetime import datetime

_ALLOWED_ROLES = frozenset({"manager", "owner", "hr_manager"})
_PERMISSION = "staff.shift_swap.review"


def _aware_timestamp(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a timezone-aware ISO timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be a timezone-aware ISO timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must be a timezone-aware ISO timestamp")
    return parsed


def manager_shift_swap_review_inbox(*, principal, db, limit=50):
    """Return minimal same-venue accepted offers requiring manager review.

    Venue scope is derived exclusively from the authenticated principal. The
    projection deliberately excludes notes, employee contact details, pay,
    attendance and any caller-supplied venue selector.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in _ALLOWED_ROLES:
        raise PermissionError("manager role required")
    if _PERMISSION not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("shift-swap review capability required")
    venue = getattr(principal, "venue_id", None)
    manager_staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(manager_staff_id, str) or not manager_staff_id.strip():
        raise PermissionError("trusted manager identity required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")

    rows = db.execute(
        "SELECT offer_id, status, roster_revision, payload "
        "FROM shift_swap_offers WHERE venue_id=? AND status='pending_manager' "
        "ORDER BY offer_id ASC LIMIT ?", (venue, limit + 1)
    ).fetchall()
    items = []
    for offer_id, status, revision, raw in rows:
        try:
            offer = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            raise ValueError("invalid persisted shift-swap offer") from None
        if (not isinstance(offer, dict) or offer.get("venue_id") != venue
                or offer.get("id") != offer_id or offer.get("status") != status
                or offer.get("manager_review_required") is not True
                or offer.get("recipient_decision") != "accept"):
            raise ValueError("inconsistent manager-review offer projection")
        if type(revision) is not int or revision < 1 or offer.get("roster_revision") != revision:
            raise ValueError("invalid offer roster revision")
        sender = offer.get("offered_by_staff_id")
        recipient = offer.get("recipient_staff_id")
        shift_id = offer.get("shift_id")
        if any(not isinstance(value, str) or not value.strip()
               for value in (sender, recipient, shift_id)) or sender == recipient:
            raise ValueError("invalid offer participant or shift identity")
        accepted_at = _aware_timestamp(offer.get("responded_at_utc"), "responded_at_utc")
        reviewable = manager_staff_id not in (sender, recipient)
        items.append({
            "offer_id": offer_id,
            "shift_id": shift_id,
            "offered_by_staff_id": sender,
            "recipient_staff_id": recipient,
            "roster_revision": revision,
            "accepted_at_utc": accepted_at.isoformat(),
            "state": "awaiting_manager_review",
            "reviewable_by_current_manager": reviewable,
        })

    truncated = len(items) > limit
    return {
        "offers": items[:limit],
        "count": min(len(items), limit),
        "truncated": truncated,
        "data_scope": "same_venue_shift_swap_review_queue",
        "roster_mutated": False,
        "notifications_sent": False,
    }
