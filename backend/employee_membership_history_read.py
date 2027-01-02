"""Employee self-service projection of the employee's own membership lifecycle.

Domain-only primitive: no HTTP route or client-selected tenant scope. Identity,
business and venue are resolved from a verified server session. Internal actor
IDs and manager-only reason categories are intentionally not projected.
"""
from __future__ import annotations

from staff_membership_event_page import list_membership_event_page


def employee_membership_history(
    store, *, principal, membership_id: str, after_revision: int = 0, limit: int = 25
) -> dict:
    """Return a bounded, privacy-minimal lifecycle page for the authenticated member."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    business_id = getattr(principal, "business_id", None)
    venue_id = getattr(principal, "venue_id", None)
    staff_identity_id = getattr(principal, "staff_identity_id", None)
    for name, value in (("business", business_id), ("venue", venue_id),
                        ("staff identity", staff_identity_id)):
        if not isinstance(value, str) or not value.strip():
            raise PermissionError(f"trusted {name} scope required")
    if not isinstance(membership_id, str) or not membership_id.strip():
        raise ValueError("membership_id required")

    membership = store.get(
        business_id=business_id, venue_id=venue_id, membership_id=membership_id
    )
    # Do not distinguish a foreign membership from an unknown one.
    if membership is None or membership.get("staff_identity_id") != staff_identity_id:
        return {"events": [], "next_after_revision": None, "has_more": False}

    page = list_membership_event_page(
        store, business_id=business_id, venue_id=venue_id,
        membership_id=membership_id, after_revision=after_revision, limit=limit,
    )
    # Employee sees their own membership state timeline, not internal reviewer
    # identities or free-form/manager reason metadata.
    return {
        "events": [{
            "membership_id": event["membership_id"],
            "revision": event["revision"],
            "from_state": event["from_state"],
            "to_state": event["to_state"],
            "occurred_at": event["occurred_at"],
        } for event in page["events"]],
        "next_after_revision": page["next_after_revision"],
        "has_more": page["has_more"],
        "data_scope": "own_membership_lifecycle_only",
    }
