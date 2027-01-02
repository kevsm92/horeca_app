"""Venue-scoped staff identity lifecycle primitives.

Persistence and authorization belong to the calling service. Resolve venue and
authorize the actor before invoking these pure transition rules. No personal
contact or health data is stored in this domain object.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class StaffStatus(str, Enum):
    INVITED = "INVITED"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    OFFBOARDED = "OFFBOARDED"


_ALLOWED_TRANSITIONS = {
    StaffStatus.INVITED: {StaffStatus.ACTIVE, StaffStatus.OFFBOARDED},
    StaffStatus.ACTIVE: {StaffStatus.SUSPENDED, StaffStatus.OFFBOARDED},
    StaffStatus.SUSPENDED: {StaffStatus.ACTIVE, StaffStatus.OFFBOARDED},
    StaffStatus.OFFBOARDED: set(),
}


@dataclass(frozen=True)
class StaffIdentity:
    staff_id: str
    venue_id: str
    status: StaffStatus
    revision: int = 1


@dataclass(frozen=True)
class StaffLifecycleEvent:
    event_id: str
    staff_id: str
    venue_id: str
    from_status: StaffStatus
    to_status: StaffStatus
    actor_id: str
    occurred_at: datetime
    reason_code: str


def transition_staff(
    identity: StaffIdentity,
    *,
    target: StaffStatus,
    expected_revision: int,
    event_id: str,
    actor_id: str,
    occurred_at: datetime,
    reason_code: str,
) -> tuple[StaffIdentity, StaffLifecycleEvent]:
    """Return a new revision and immutable event; never mutate the input.

    The caller must enforce manager/HR capability, tenant scope, unique event
    IDs and transactional persistence. This function is not an HTTP endpoint.
    """
    if not isinstance(identity, StaffIdentity):
        raise ValueError("identity is required")
    if (
        not isinstance(identity.staff_id, str)
        or not identity.staff_id.strip()
        or not isinstance(identity.venue_id, str)
        or not identity.venue_id.strip()
    ):
        raise ValueError("staff and venue scope are required")
    if not isinstance(identity.status, StaffStatus):
        raise ValueError("invalid current staff status")
    if not isinstance(identity.revision, int) or isinstance(identity.revision, bool) or identity.revision < 1:
        raise ValueError("revision must be a positive integer")
    if expected_revision != identity.revision:
        raise ValueError("revision conflict")
    if not isinstance(target, StaffStatus) or target not in _ALLOWED_TRANSITIONS[identity.status]:
        raise ValueError("invalid staff lifecycle transition")
    for value, field in (
        (event_id, "event_id"),
        (actor_id, "actor_id"),
        (reason_code, "reason_code"),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} is required")
    if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("occurred_at must be timezone-aware")

    event = StaffLifecycleEvent(
        event_id=event_id,
        staff_id=identity.staff_id,
        venue_id=identity.venue_id,
        from_status=identity.status,
        to_status=target,
        actor_id=actor_id,
        occurred_at=occurred_at,
        reason_code=reason_code,
    )
    updated = StaffIdentity(
        staff_id=identity.staff_id,
        venue_id=identity.venue_id,
        status=target,
        revision=identity.revision + 1,
    )
    return updated, event
