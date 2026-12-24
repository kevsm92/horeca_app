"""Venue-scoped staff role-grant policy; persistence belongs to the service."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .staff_identity import StaffIdentity, StaffStatus
from roster_manager_read import Principal


class StaffRole(str, Enum):
    STAFF = "staff"
    SUPERVISOR = "supervisor"
    MANAGER = "manager"
    OWNER = "owner"


@dataclass(frozen=True)
class StaffRoleGrant:
    grant_id: str
    staff_id: str
    venue_id: str
    role: StaffRole
    granted_by: str
    granted_at: datetime


def issue_staff_role_grant(
    identity: StaffIdentity,
    *,
    actor: Principal,
    role: StaffRole,
    grant_id: str,
    granted_at: datetime,
) -> StaffRoleGrant:
    """Authorize and describe one grant; caller persists it transactionally.

    Venue identity and actor role must come from trusted server-side records.
    Managers may grant staff/supervisor; owners may additionally grant manager.
    Owner grants are deliberately out-of-band to prevent in-app owner escalation.
    """
    if not isinstance(identity, StaffIdentity):
        raise ValueError("staff identity is required")
    if not isinstance(actor, Principal) or not actor.authenticated:
        raise PermissionError("authenticated actor required")
    if not actor.staff_id or not actor.venue_id:
        raise PermissionError("actor identity and venue are required")
    if actor.venue_id != identity.venue_id:
        raise PermissionError("cross-venue role grant denied")
    if actor.staff_id == identity.staff_id:
        raise PermissionError("self role grant denied")
    if actor.role == "manager":
        allowed = {StaffRole.STAFF, StaffRole.SUPERVISOR}
    elif actor.role == "owner":
        allowed = {StaffRole.STAFF, StaffRole.SUPERVISOR, StaffRole.MANAGER}
    else:
        raise PermissionError("manager or owner role required")
    if not isinstance(role, StaffRole) or role not in allowed:
        raise PermissionError("role grant exceeds actor authority")
    if identity.status not in (StaffStatus.INVITED, StaffStatus.ACTIVE):
        raise ValueError("role can only be granted to invited or active staff")
    if not isinstance(grant_id, str) or not grant_id.strip():
        raise ValueError("grant_id is required")
    if not isinstance(granted_at, datetime) or granted_at.tzinfo is None or granted_at.utcoffset() is None:
        raise ValueError("granted_at must be timezone-aware")
    return StaffRoleGrant(
        grant_id=grant_id,
        staff_id=identity.staff_id,
        venue_id=identity.venue_id,
        role=role,
        granted_by=actor.staff_id,
        granted_at=granted_at,
    )
