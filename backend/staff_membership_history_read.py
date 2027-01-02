"""Manager-authorized read boundary for venue membership lifecycle history.

This is an offline service primitive, not an HTTP endpoint. The principal must
come from a verified server session; venue and business scope are never accepted
from request data. The store performs the final SQL scope filtering.
"""
from __future__ import annotations

from staff_membership_event_page import list_membership_event_page


HISTORY_READ_CAPABILITY = "staff.membership.history.read"


def manager_membership_history(
    store,
    *,
    principal,
    membership_id: str,
    after_revision: int = 0,
    limit: int = 25,
) -> dict:
    """Return a bounded lifecycle history page after fail-closed authorization."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    business_id = getattr(principal, "business_id", None)
    venue_id = getattr(principal, "venue_id", None)
    capabilities = getattr(principal, "capabilities", frozenset())
    if not isinstance(business_id, str) or not business_id.strip():
        raise PermissionError("trusted business scope required")
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue scope required")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("manager authorization required")
    if HISTORY_READ_CAPABILITY not in capabilities:
        raise PermissionError("membership history capability required")
    if not isinstance(membership_id, str) or not membership_id.strip():
        raise ValueError("membership_id required")

    membership = store.get(
        business_id=business_id,
        venue_id=venue_id,
        membership_id=membership_id,
    )
    if membership is None:
        # Do not distinguish an unknown ID from an out-of-scope membership.
        return {"events": [], "next_after_revision": None, "has_more": False}
    return list_membership_event_page(
        store,
        business_id=business_id,
        venue_id=venue_id,
        membership_id=membership_id,
        after_revision=after_revision,
        limit=limit,
    )
