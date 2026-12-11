"""Venue-scoped staff membership transition policy.

Pure domain function only: callers must persist membership + event atomically,
enforce unique idempotency keys, and revoke membership-bound sessions in the
same transaction when deactivating. No HTTP or credential handling lives here.
"""
from datetime import datetime, timezone

STATES = frozenset({"pending", "active", "inactive"})
MANAGER_CAPABILITIES = {
    ("pending", "active"): "staff.membership.activate",
    ("pending", "inactive"): "staff.membership.cancel",
    ("active", "inactive"): "staff.membership.deactivate",
}


def transition_membership(*, membership, principal, target_state,
                          expected_revision, event_id, occurred_at,
                          reason_category=None):
    """Return a new membership and append-only event, or fail closed.

    The caller supplies already authenticated server context and a UTC server
    timestamp. Client request bodies must never be mapped directly to principal.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = membership.get("venue_id")
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("membership venue required")
    if getattr(principal, "venue_id", None) != venue_id:
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("membership manager role required")

    current = membership.get("status")
    if current not in STATES or target_state not in STATES:
        raise ValueError("invalid membership state")
    capability = MANAGER_CAPABILITIES.get((current, target_state))
    if capability is None:
        raise ValueError("unsupported membership transition")
    if capability not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("membership capability required")
    revision = membership.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("invalid membership revision")
    if isinstance(expected_revision, bool) or expected_revision != revision:
        raise RuntimeError("membership revision conflict")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("server timestamp must be timezone-aware")
    if target_state == "inactive":
        if reason_category not in {"left", "contract_ended", "access_review", "onboarding_cancelled"}:
            raise ValueError("approved reason category required")
    elif reason_category is not None:
        raise ValueError("reason category is only valid for deactivation")

    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id:
        raise PermissionError("authenticated actor identity required")

    updated = dict(membership)
    updated.update(status=target_state, revision=revision + 1)
    event = {
        "event_id": event_id,
        "membership_id": membership.get("membership_id"),
        "venue_id": venue_id,
        "from_state": current,
        "to_state": target_state,
        "revision": revision + 1,
        "actor_id": actor_id,
        "occurred_at": occurred_at.astimezone(timezone.utc).isoformat(),
        "reason_category": reason_category,
        # Explicit transaction-layer instruction; this pure function does not revoke sessions.
        "sessions_revocation_required": target_state == "inactive",
    }
    return updated, event
