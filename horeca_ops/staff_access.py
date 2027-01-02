"""Pure, fail-closed venue-scoped staff capability policy.

This module deliberately has no HTTP, persistence, or credential handling.
Callers must supply the authenticated principal and server-resolved venue.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class StaffPrincipal:
    actor_id: str
    venue_id: str
    status: str

@dataclass(frozen=True)
class CapabilityGrant:
    actor_id: str
    venue_id: str
    capability: str
    starts_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None

def _aware(value: datetime, field: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")

def has_capability(*, principal: StaffPrincipal, grant: CapabilityGrant | None,
                   server_venue_id: str, capability: str, at: datetime) -> bool:
    """Return whether an active principal has one exact capability now."""
    _aware(at, "at")
    if not isinstance(principal, StaffPrincipal) or not isinstance(grant, CapabilityGrant):
        return False
    if not all(isinstance(v, str) and v.strip() for v in (principal.actor_id, principal.venue_id, server_venue_id, capability)):
        return False
    if principal.status != "ACTIVE" or principal.venue_id != server_venue_id or grant.venue_id != server_venue_id:
        return False
    if grant.actor_id != principal.actor_id or grant.capability != capability:
        return False
    try:
        _aware(grant.starts_at, "grant.starts_at")
        if grant.expires_at is not None: _aware(grant.expires_at, "grant.expires_at")
        if grant.revoked_at is not None: _aware(grant.revoked_at, "grant.revoked_at")
    except (AttributeError, TypeError, ValueError):
        return False
    if grant.expires_at is not None and grant.expires_at <= grant.starts_at: return False
    if at < grant.starts_at: return False
    if grant.expires_at is not None and at >= grant.expires_at: return False
    if grant.revoked_at is not None and grant.revoked_at <= at: return False
    return True

def can_read_staff_record(*, principal: StaffPrincipal, target_staff_id: str,
                          grant: CapabilityGrant | None, server_venue_id: str,
                          at: datetime) -> bool:
    """Authorize ordinary staff-record reads without exposing privileged HR data.

    An active employee may read their own ordinary staff record. Reading another
    employee record requires the exact staff.records.read:any grant. Venue scope
    is always checked against the server-resolved venue. This policy does not
    authorize payroll, medical/absence details, disciplinary records or HR files.
    """
    _aware(at, "at")
    if not isinstance(principal, StaffPrincipal) or principal.status != "ACTIVE":
        return False
    if not all(isinstance(v, str) and v.strip() for v in (principal.actor_id, principal.venue_id, target_staff_id, server_venue_id)):
        return False
    if principal.venue_id != server_venue_id:
        return False
    if target_staff_id == principal.actor_id:
        return True
    return has_capability(principal=principal, grant=grant, server_venue_id=server_venue_id, capability="staff.records.read:any", at=at)
