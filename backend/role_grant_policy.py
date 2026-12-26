"""Pure fail-closed venue role-grant lifecycle policy; persistence is external."""
from datetime import datetime, timezone

ALLOWED_ROLES = frozenset({"staff", "shift_lead", "manager", "hr_manager"})


def grant_role(*, membership, principal, role_code, grant_id, expected_revision,
               permission_set_version, granted_at, expires_at=None):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = membership.get("venue_id")
    staff_id = membership.get("staff_id")
    if not isinstance(venue_id, str) or not venue_id or not isinstance(staff_id, str) or not staff_id:
        raise ValueError("membership scope required")
    if getattr(principal, "venue_id", None) != venue_id:
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "role", None) not in {"owner", "manager", "hr_manager"}:
        raise PermissionError("role administrator required")
    if "staff.roles.grant" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("role grant capability required")
    if membership.get("status") != "active":
        raise ValueError("active membership required")
    actor = getattr(principal, "actor_id", None)
    if actor == staff_id:
        raise PermissionError("self-grant is forbidden")
    if role_code not in ALLOWED_ROLES:
        raise ValueError("unsupported role code")
    if not isinstance(grant_id, str) or not grant_id.strip():
        raise ValueError("grant id required")
    revision = membership.get("revision")
    if (isinstance(revision, bool) or not isinstance(revision, int) or revision < 1
            or isinstance(expected_revision, bool) or expected_revision != revision):
        raise RuntimeError("membership revision conflict")
    if not isinstance(permission_set_version, str) or not permission_set_version.strip():
        raise ValueError("permission set version required")
    if not isinstance(actor, str) or not actor:
        raise PermissionError("actor identity required")
    if not isinstance(granted_at, datetime) or granted_at.tzinfo is None or granted_at.utcoffset() is None:
        raise ValueError("grant timestamp must be timezone-aware")
    if expires_at is not None:
        if not isinstance(expires_at, datetime) or expires_at.tzinfo is None or expires_at.utcoffset() is None:
            raise ValueError("expiry must be timezone-aware")
        if expires_at <= granted_at:
            raise ValueError("expiry must follow grant time")
    return {
        "grant_id": grant_id, "venue_id": venue_id, "staff_id": staff_id,
        "role_code": role_code, "permission_set_version": permission_set_version,
        "granted_by": actor, "granted_at": granted_at.astimezone(timezone.utc).isoformat(),
        "expires_at": expires_at.astimezone(timezone.utc).isoformat() if expires_at else None,
        "revision": revision + 1, "revoked_at": None, "revoked_by": None,
    }


def is_grant_active(*, grant, membership, now, enabled_permission_set_versions):
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    if grant.get("venue_id") != membership.get("venue_id") or grant.get("staff_id") != membership.get("staff_id"):
        return False
    if membership.get("status") != "active" or grant.get("revoked_at") is not None:
        return False
    if grant.get("role_code") not in ALLOWED_ROLES:
        return False
    if grant.get("permission_set_version") not in enabled_permission_set_versions:
        return False
    expiry = grant.get("expires_at")
    if expiry is not None:
        parsed = datetime.fromisoformat(expiry)
        if parsed.tzinfo is None or parsed.utcoffset() is None or now >= parsed:
            return False
    return True
