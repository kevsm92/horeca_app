"""Read-only, venue-scoped history of manager shift-swap decisions."""
import json
from datetime import datetime

_ALLOWED_ROLES = frozenset({"manager", "owner", "hr_manager"})
_PERMISSION = "staff.shift_swap.review"


def manager_shift_swap_review_history(*, principal, db, limit=50):
    """Return minimal decision evidence for the principal's own venue.

    This is an offline SQLite read model. It accepts no venue selector and
    never returns offer payloads, notes, employee contact data, pay, or health.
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
        "SELECT event_id, offer_id, actor_id, decision, reviewed_at, payload "
        "FROM shift_swap_manager_reviews WHERE venue_id=? "
        "ORDER BY julianday(reviewed_at) DESC, event_id DESC LIMIT ?",
        (venue, limit + 1),
    ).fetchall()
    items = []
    for event_id, offer_id, actor_id, decision, reviewed_at, raw in rows:
        if any(not isinstance(value, str) or not value.strip()
               for value in (event_id, offer_id, actor_id, reviewed_at)):
            raise ValueError("invalid persisted manager review identity")
        if decision not in ("approve", "reject"):
            raise ValueError("invalid persisted manager review decision")
        try:
            timestamp = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("invalid persisted manager review timestamp") from None
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("manager review timestamp must be timezone-aware")
        try:
            evidence = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            raise ValueError("invalid persisted manager review evidence") from None
        expected = {
            "event_id": event_id, "venue_id": venue, "offer_id": offer_id,
            "actor_id": actor_id, "decision": decision, "reviewed_at": reviewed_at,
        }
        if not isinstance(evidence, dict) or any(evidence.get(k) != v for k, v in expected.items()):
            raise ValueError("manager review evidence does not match ledger columns")
        items.append({
            "event_id": event_id,
            "offer_id": offer_id,
            "actor_id": actor_id,
            "decision": decision,
            "reviewed_at_utc": timestamp.isoformat(),
        })
    truncated = len(items) > limit
    return {
        "reviews": items[:limit],
        "count": min(len(items), limit),
        "truncated": truncated,
        "data_scope": "same_venue_shift_swap_manager_review_history",
    }
