"""Venue-scoped staff directory primitives.

This is a domain layer only: it is not an authentication mechanism or an HTTP
authorization boundary. Callers must resolve venue scope from trusted server
context before invoking it. Records in examples/tests must remain fictional.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


ALLOWED_ROLES = frozenset({"owner", "manager", "supervisor", "staff", "kitchen", "bar", "host"})


@dataclass(frozen=True)
class StaffIdentity:
    staff_id: str
    venue_id: str
    display_name: str
    role: str
    active: bool = True

    def __post_init__(self) -> None:
        for field_name in ("staff_id", "venue_id", "display_name"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if self.role not in ALLOWED_ROLES:
            raise ValueError("role is not an allowed HORECA staff role")
        if not isinstance(self.active, bool):
            raise ValueError("active must be a boolean")


def list_venue_staff(
    records: Iterable[StaffIdentity], *, venue_id: str, include_inactive: bool = False
) -> tuple[StaffIdentity, ...]:
    """Return only records for the trusted, caller-resolved venue.

    The venue_id argument must never be copied directly from an untrusted
    request. This pure helper deliberately does not claim to enforce RBAC.
    """
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id must be a non-empty string")
    if not isinstance(include_inactive, bool):
        raise ValueError("include_inactive must be a boolean")
    return tuple(
        sorted(
            (
                person
                for person in records
                if person.venue_id == venue_id and (include_inactive or person.active)
            ),
            key=lambda person: (person.display_name.casefold(), person.staff_id),
        )
    )
