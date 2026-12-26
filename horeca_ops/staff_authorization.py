"""Pure, fail-closed staff capability policy; no HTTP or persistence side effects."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Sequence

KNOWN_CAPABILITIES = frozenset({
    "roster.read",
    "roster.write",
    "attendance.manager_read",
    "hr.absence_sensitive.read",
})


@dataclass(frozen=True)
class Principal:
    subject_id: str
    authenticated: bool
    session_revoked: bool = False
    session_expires_at: Optional[datetime] = None


@dataclass(frozen=True)
class StaffIdentity:
    staff_id: str
    active: bool
    business_id: str
    venue_ids: frozenset[str]


@dataclass(frozen=True)
class CapabilityGrant:
    grant_id: str
    subject_id: str
    business_id: str
    venue_id: str
    capability: str
    effective_from: datetime
    effective_until: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    issuer_id: Optional[str] = None
    revision: int = 1


def evaluate_capability(
    principal: Optional[Principal],
    staff: Optional[StaffIdentity],
    resolved_venue_id: Optional[str],
    capability: Optional[str],
    grants: Optional[Sequence[CapabilityGrant]],
    now: datetime,
) -> tuple[bool, str]:
    """Evaluate an exact venue grant against trusted, server-resolved snapshots.

    The caller must load principal, staff, venue membership and grants from
    trusted services. Client-provided venue IDs, status and timestamps are not
    authoritative. Any absent or malformed security input denies access.
    """
    def deny(reason: str) -> tuple[bool, str]:
        return False, reason

    if not isinstance(now, datetime) or now.tzinfo is None:
        return deny("invalid_evaluation_time")
    if principal is None or not principal.subject_id:
        return deny("missing_principal")
    if not principal.authenticated or principal.session_revoked:
        return deny("unauthenticated_or_revoked")
    if principal.session_expires_at is not None:
        expiry = principal.session_expires_at
        if expiry.tzinfo is None or now >= expiry:
            return deny("expired_or_invalid_session")
    if staff is None or not resolved_venue_id:
        return deny("missing_staff_or_venue")
    if not staff.staff_id or not staff.business_id or not staff.active:
        return deny("inactive_or_invalid_staff")
    if resolved_venue_id not in staff.venue_ids:
        return deny("venue_not_authorized")
    if capability not in KNOWN_CAPABILITIES:
        return deny("unknown_capability")
    if grants is None:
        return deny("grant_store_unavailable")

    seen_ids: set[str] = set()
    for grant in grants:
        if not isinstance(grant, CapabilityGrant) or not grant.grant_id:
            return deny("invalid_grant_record")
        if grant.grant_id in seen_ids:
            continue
        seen_ids.add(grant.grant_id)
        if (
            grant.revision < 1
            or not grant.issuer_id
            or not isinstance(grant.effective_from, datetime)
            or grant.effective_from.tzinfo is None
            or (grant.effective_until is not None and grant.effective_until.tzinfo is None)
            or (grant.revoked_at is not None and grant.revoked_at.tzinfo is None)
        ):
            continue
        if (
            grant.subject_id == principal.subject_id
            and grant.business_id == staff.business_id
            and grant.venue_id == resolved_venue_id
            and grant.capability == capability
            and grant.effective_from <= now
            and (grant.effective_until is None or now < grant.effective_until)
            and (grant.revoked_at is None or now < grant.revoked_at)
        ):
            return True, "exact_active_grant"
    return deny("no_effective_exact_grant")
