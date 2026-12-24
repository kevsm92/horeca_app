from datetime import datetime, timezone

import pytest

from horeca_ops.staff_identity import StaffIdentity, StaffStatus
from horeca_ops.staff_roles import StaffRole, issue_staff_role_grant
from roster_manager_read import Principal

NOW = datetime(2026, 12, 24, 4, tzinfo=timezone.utc)


def grant(actor, identity=None, role=StaffRole.STAFF):
    return issue_staff_role_grant(
        identity or StaffIdentity("worker-1", "venue-a", StaffStatus.ACTIVE),
        actor=actor, role=role, grant_id="grant-1", granted_at=NOW,
    )


def test_manager_can_grant_staff_and_supervisor_only():
    actor = Principal("manager-1", "venue-a", "manager", True)
    assert grant(actor).role is StaffRole.STAFF
    assert grant(actor, role=StaffRole.SUPERVISOR).granted_by == "manager-1"
    with pytest.raises(PermissionError, match="exceeds actor authority"):
        grant(actor, role=StaffRole.MANAGER)
    with pytest.raises(PermissionError, match="exceeds actor authority"):
        grant(actor, role=StaffRole.OWNER)


def test_owner_can_grant_manager_but_not_owner():
    actor = Principal("owner-1", "venue-a", "owner", True)
    assert grant(actor, role=StaffRole.MANAGER).role is StaffRole.MANAGER
    with pytest.raises(PermissionError, match="exceeds actor authority"):
        grant(actor, role=StaffRole.OWNER)


def test_requires_authenticated_actor_and_matching_venue():
    with pytest.raises(PermissionError, match="authenticated actor"):
        grant(Principal("m", "venue-a", "manager", False))
    with pytest.raises(PermissionError, match="cross-venue"):
        grant(Principal("m", "venue-b", "manager", True))


def test_denies_self_grant_and_non_manager_actor():
    with pytest.raises(PermissionError, match="self role grant"):
        grant(Principal("worker-1", "venue-a", "owner", True))
    with pytest.raises(PermissionError, match="manager or owner"):
        grant(Principal("staff-2", "venue-a", "staff", True))


def test_suspended_or_offboarded_staff_cannot_receive_grant():
    actor = Principal("manager-1", "venue-a", "manager", True)
    for status in (StaffStatus.SUSPENDED, StaffStatus.OFFBOARDED):
        with pytest.raises(ValueError, match="invited or active"):
            grant(actor, StaffIdentity("worker-1", "venue-a", status))


def test_invited_staff_can_receive_preboarding_grant():
    actor = Principal("manager-1", "venue-a", "manager", True)
    record = grant(actor, StaffIdentity("worker-1", "venue-a", StaffStatus.INVITED))
    assert (record.staff_id, record.venue_id, record.role) == (
        "worker-1", "venue-a", StaffRole.STAFF
    )


def test_requires_stable_grant_id_and_aware_timestamp():
    actor = Principal("manager-1", "venue-a", "manager", True)
    identity = StaffIdentity("worker-1", "venue-a", StaffStatus.ACTIVE)
    with pytest.raises(ValueError, match="grant_id"):
        issue_staff_role_grant(
            identity, actor=actor, role=StaffRole.STAFF, grant_id=" ", granted_at=NOW
        )
    with pytest.raises(ValueError, match="timezone-aware"):
        issue_staff_role_grant(
            identity, actor=actor, role=StaffRole.STAFF, grant_id="g",
            granted_at=datetime(2026, 12, 24),
        )
