"""Fail-closed preflight policy for same-business staff venue transfers.

This policy does not mutate persistence. Callers must derive principal and both
venue/business scopes from authenticated server state, then execute the
revision-checked transfer in one database transaction.
"""


def authorize_staff_venue_transfer(*, source_membership, destination_membership,
                                   destination_venue_id, principal, business_id):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")

    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("authenticated actor identity required")
    if not isinstance(business_id, str) or not business_id.strip():
        raise ValueError("trusted business scope required")

    capabilities = getattr(principal, "capabilities", frozenset())
    if "staff.membership.transfer" not in capabilities:
        raise PermissionError("staff transfer capability required")

    venue_ids = getattr(principal, "authorized_venue_ids", frozenset())
    if not isinstance(venue_ids, (set, frozenset, tuple, list)):
        raise PermissionError("trusted venue authority required")

    if not isinstance(source_membership, dict):
        raise ValueError("source membership required")
    if not isinstance(destination_membership, (dict, type(None))):
        raise ValueError("destination membership is invalid")
    if not isinstance(destination_venue_id, str) or not destination_venue_id.strip():
        raise ValueError("trusted destination venue scope required")
    if destination_venue_id not in venue_ids:
        raise PermissionError("transfer authority denied")

    source_venue = source_membership.get("venue_id")
    source_business = source_membership.get("business_id")
    staff_id = source_membership.get("staff_identity_id")
    source_state = source_membership.get("state")
    if not all(isinstance(v, str) and v.strip() for v in
               (source_venue, source_business, staff_id)):
        raise ValueError("source membership scope is incomplete")
    if source_business != business_id or source_venue not in venue_ids:
        raise PermissionError("transfer authority denied")
    if source_state != "active":
        raise ValueError("source membership must be active")

    if destination_membership is not None:
        destination_venue = destination_membership.get("venue_id")
        if destination_venue != destination_venue_id:
            raise PermissionError("transfer authority denied")
        destination_business = destination_membership.get("business_id")
        destination_staff = destination_membership.get("staff_identity_id")
        destination_state = destination_membership.get("state")
        if not all(isinstance(v, str) and v.strip() for v in
                   (destination_venue, destination_business, destination_staff)):
            raise ValueError("destination membership scope is incomplete")
        if (destination_business != business_id or destination_venue not in venue_ids
                or destination_staff != staff_id):
            raise PermissionError("transfer authority denied")
        if destination_state != "ended":
            raise ValueError("destination membership must be absent or ended")
    else:
        destination_venue = destination_venue_id

    if destination_venue == source_venue:
        raise ValueError("source and destination venues must differ")

    return {
        "staff_identity_id": staff_id,
        "business_id": business_id,
        "source_venue_id": source_venue,
        "destination_venue_id": destination_venue,
        "actor_id": actor_id,
    }
