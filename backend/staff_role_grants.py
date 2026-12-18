"""Venue-scoped staff role-grant policy; persistence must be transactional.

This module does not authenticate principals or persist grants. Callers must
supply trusted server-resolved context and atomically store the grant + event.
"""
from datetime import datetime, timezone

FORBIDDEN_SELF_SERVICE_ROLES = frozenset({"owner", "hr_manager", "manager", "system_admin"})


def create_staff_role_grant(*, membership, principal, role_code, grant_id,
                            event_id, expected_revision, current_revision,
                            occurred_at, existing_grants=()):
    """Authorize one least-privilege role grant and return grant + audit event.

    assignable_roles must come from trusted venue policy, not request data.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = membership.get("venue_id")
    staff_id = membership.get("staff_identity_id")
    membership_id = membership.get("membership_id")
    if not all(isinstance(value, str) and value for value in (venue_id, staff_id, membership_id)):
        raise ValueError("complete membership scope required")
    if getattr(principal, "venue_id", None) != venue_id:
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("staff role administrator required")
    if "staff.roles.assign" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("role assignment capability required")
    if membership.get("status") != "active":
        raise ValueError("roles may be granted only to active memberships")
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id:
        raise PermissionError("authenticated actor identity required")
    if actor_id == staff_id:
        raise PermissionError("self-assignment is not permitted")

    if not isinstance(role_code, str) or not role_code or len(role_code) > 64:
        raise ValueError("invalid role code")
    assignable = getattr(principal, "assignable_roles", frozenset())
    if role_code not in assignable or role_code in FORBIDDEN_SELF_SERVICE_ROLES:
        raise PermissionError("role is not assignable by this principal")
    if not isinstance(grant_id, str) or not grant_id.strip():
        raise ValueError("grant id required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if isinstance(current_revision, bool) or not isinstance(current_revision, int) or current_revision < 1:
        raise ValueError("invalid role-set revision")
    if isinstance(expected_revision, bool) or expected_revision != current_revision:
        raise RuntimeError("role-set revision conflict")
    if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("server timestamp must be timezone-aware")

    for grant in existing_grants:
        if (grant.get("venue_id") == venue_id and
                grant.get("staff_identity_id") == staff_id and
                grant.get("role_code") == role_code and
                grant.get("status") == "active"):
            raise ValueError("active role grant already exists")

    granted_at = occurred_at.astimezone(timezone.utc).isoformat()
    grant = {
        "grant_id": grant_id,
        "venue_id": venue_id,
        "membership_id": membership_id,
        "staff_identity_id": staff_id,
        "role_code": role_code,
        "status": "active",
        "revision": current_revision + 1,
        "granted_at": granted_at,
        "granted_by_actor_id": actor_id,
    }
    event = {
        "event_id": event_id,
        "venue_id": venue_id,
        "membership_id": membership_id,
        "staff_identity_id": staff_id,
        "grant_id": grant_id,
        "role_code": role_code,
        "action": "granted",
        "actor_id": actor_id,
        "occurred_at": granted_at,
        "role_set_revision": current_revision + 1,
    }
    return grant, event
