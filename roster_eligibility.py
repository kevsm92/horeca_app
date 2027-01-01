"""Fail-closed station/role eligibility for venue-scoped roster assignments.

Eligibility grants must be loaded from trusted venue-scoped storage by the caller;
client-supplied grants are never authoritative.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StationRoleGrant:
    venue_id: str
    staff_id: str
    role: str
    station: str


def validate_roster_assignment(
    *, venue_id: str, staff_id: str, role: str, station: str,
    trusted_grants: set[StationRoleGrant] | frozenset[StationRoleGrant],
) -> None:
    """Require an exact, same-venue grant for one staff/role/station tuple."""
    for field, value in (("venue_id", venue_id), ("staff_id", staff_id),
                         ("role", role), ("station", station)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
    if not isinstance(trusted_grants, (set, frozenset)):
        raise TypeError("trusted_grants must be loaded as a trusted set")
    if any(not isinstance(grant, StationRoleGrant) for grant in trusted_grants):
        raise TypeError("trusted_grants contains an invalid grant")
    if any(grant.venue_id != venue_id for grant in trusted_grants):
        raise PermissionError("cross-venue eligibility data rejected")
    if StationRoleGrant(venue_id, staff_id, role, station) not in trusted_grants:
        raise PermissionError("staff member is not authorized for this role and station")
