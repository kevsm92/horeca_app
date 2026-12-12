"""Authorization policy for issuing invitations to pending venue staff memberships.

This pure policy consumes server-resolved context only. It does not create tokens,
persist invitations, send communications, or activate accounts.
"""


def authorize_invitation_issue(*, membership, principal):
    """Return trusted invitation scope after manager/capability checks."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")

    venue_id = membership.get("venue_id")
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("membership venue required")
    if getattr(principal, "venue_id", None) != venue_id:
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("staff invitation manager role required")
    if "staff.invitation.issue" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("staff invitation capability required")
    if membership.get("status") != "pending":
        raise ValueError("invitation requires pending membership")

    membership_id = membership.get("membership_id")
    if not isinstance(membership_id, str) or not membership_id:
        raise ValueError("membership id required")
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id:
        raise PermissionError("authenticated actor identity required")

    # Callers must still enforce transactional uniqueness, token secrecy,
    # expiry, destination verification, audit append and idempotent persistence.
    return {
        "membership_id": membership_id,
        "venue_id": venue_id,
        "issued_by_actor_id": actor_id,
    }
