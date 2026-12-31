"""Fail-closed station-role eligibility check for venue roster assignment.

This pure policy helper consumes trusted, venue-scoped membership and role-grant
records loaded by the caller. It does not persist assignments or infer skills.
"""
from datetime import datetime

try:
    from .role_grant_policy import ALLOWED_ROLES, is_grant_active
except ImportError:  # direct import with backend/ on PYTHONPATH in the test lane
    from role_grant_policy import ALLOWED_ROLES, is_grant_active


def station_assignment_eligibility(*, venue_id, staff_id, station, membership,
                                   grants, as_of, enabled_permission_set_versions):
    """Return a minimal eligibility decision for a single station assignment.

    station.required_role_codes is venue-configured policy. When non-empty,
    at least one active, version-enabled grant for the staff member must match.
    No grant or station policy is accepted from an untrusted request body.
    """
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise ValueError("staff_id required")
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    if not isinstance(station, dict) or station.get("venue_id") != venue_id:
        raise PermissionError("station venue mismatch")
    station_id = station.get("id")
    if not isinstance(station_id, str) or not station_id.strip():
        raise ValueError("station id required")
    if not isinstance(membership, dict):
        raise TypeError("trusted membership record required")
    if membership.get("venue_id") != venue_id or membership.get("staff_id") != staff_id:
        raise PermissionError("staff membership scope mismatch")
    if membership.get("status") != "active":
        raise PermissionError("active staff membership required")
    required = station.get("required_role_codes", [])
    if not isinstance(required, (list, tuple)) or any(
        not isinstance(role, str) or role not in ALLOWED_ROLES for role in required
    ) or len(set(required)) != len(required):
        raise ValueError("invalid station role requirements")
    if not isinstance(grants, (list, tuple)):
        raise TypeError("trusted role grant records required")
    if not isinstance(enabled_permission_set_versions, (set, frozenset, list, tuple)):
        raise TypeError("enabled permission-set versions required")
    if not required:
        return {"eligible": True, "venue_id": venue_id, "staff_id": staff_id,
                "station_id": station_id, "matched_role_code": None,
                "reason": "no_station_role_requirement"}

    active_roles = set()
    for grant in grants:
        if not isinstance(grant, dict):
            raise TypeError("invalid trusted role grant record")
        try:
            active = is_grant_active(
                grant=grant, membership=membership, now=as_of,
                enabled_permission_set_versions=set(enabled_permission_set_versions),
            )
        except (TypeError, ValueError):
            active = False
        if active:
            active_roles.add(grant.get("role_code"))
    matched = next((role for role in required if role in active_roles), None)
    if matched is None:
        raise PermissionError("active station role grant required")
    return {"eligible": True, "venue_id": venue_id, "staff_id": staff_id,
            "station_id": station_id, "matched_role_code": matched,
            "reason": "active_station_role_grant"}
