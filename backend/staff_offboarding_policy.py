"""Fail-closed authorization for staff membership offboarding.

Pure policy only: callers must perform a transactional status change, revoke
venue-scoped sessions/grants, preserve audit history and apply retention rules.
No employee records are deleted and no notifications are sent here.
"""


def authorize_staff_offboarding(*, membership, principal):
    """Return trusted offboarding scope for an authorized manager."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")

    venue_id = membership.get("venue_id")
    membership_id = membership.get("membership_id")
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("membership venue required")
    if not isinstance(membership_id, str) or not membership_id:
        raise ValueError("membership id required")
    if getattr(principal, "venue_id", None) != venue_id:
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("staff offboarding manager role required")
    if "staff.membership.offboard" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("staff offboarding capability required")
    if membership.get("status") not in ("pending", "active"):
        raise ValueError("only pending or active membership can be offboarded")

    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id:
        raise PermissionError("authenticated actor identity required")
    subject_id = membership.get("staff_identity_id")
    if not isinstance(subject_id, str) or not subject_id:
        raise ValueError("staff identity required")
    if actor_id == subject_id:
        raise PermissionError("self-offboarding requires a separate recovery workflow")

    return {
        "membership_id": membership_id,
        "venue_id": venue_id,
        "staff_identity_id": subject_id,
        "offboarded_by_actor_id": actor_id,
        "expected_status": membership["status"],
    }
