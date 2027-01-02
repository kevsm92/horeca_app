from datetime import datetime, timezone

import pytest

from horeca_ops.staff_identity import (
    StaffIdentity,
    StaffStatus,
    transition_staff,
)

NOW = datetime(2026, 12, 11, 21, 0, tzinfo=timezone.utc)


def transition(identity, target, revision=None, **overrides):
    values = dict(
        target=target,
        expected_revision=identity.revision if revision is None else revision,
        event_id="event-demo-1",
        actor_id="manager-demo",
        occurred_at=NOW,
        reason_code="WORKFORCE_STATUS_CHANGE",
    )
    values.update(overrides)
    return transition_staff(identity, **values)


def test_invitation_activation_is_immutable_and_auditable():
    original = StaffIdentity("staff-demo-1", "venue-demo", StaffStatus.INVITED)
    updated, event = transition(original, StaffStatus.ACTIVE)
    assert original.status is StaffStatus.INVITED
    assert updated.status is StaffStatus.ACTIVE and updated.revision == 2
    assert event.venue_id == "venue-demo"
    assert event.from_status is StaffStatus.INVITED
    assert event.to_status is StaffStatus.ACTIVE
    assert event.actor_id == "manager-demo"


def test_suspend_and_reactivate_advance_revision():
    identity = StaffIdentity("staff-demo-1", "venue-demo", StaffStatus.ACTIVE)
    suspended, _ = transition(identity, StaffStatus.SUSPENDED)
    active, _ = transition(suspended, StaffStatus.ACTIVE)
    assert (suspended.revision, active.revision) == (2, 3)


def test_offboarding_is_terminal():
    identity = StaffIdentity("staff-demo-1", "venue-demo", StaffStatus.ACTIVE)
    offboarded, _ = transition(identity, StaffStatus.OFFBOARDED)
    with pytest.raises(ValueError, match="invalid staff lifecycle transition"):
        transition(offboarded, StaffStatus.ACTIVE)


def test_stale_revision_fails_closed():
    identity = StaffIdentity("staff-demo-1", "venue-demo", StaffStatus.INVITED)
    with pytest.raises(ValueError, match="revision conflict"):
        transition(identity, StaffStatus.ACTIVE, revision=0)


def test_invalid_transition_is_rejected():
    identity = StaffIdentity("staff-demo-1", "venue-demo", StaffStatus.INVITED)
    with pytest.raises(ValueError, match="invalid staff lifecycle transition"):
        transition(identity, StaffStatus.SUSPENDED)


def test_naive_timestamp_and_missing_audit_fields_are_rejected():
    identity = StaffIdentity("staff-demo-1", "venue-demo", StaffStatus.INVITED)
    with pytest.raises(ValueError, match="occurred_at must be timezone-aware"):
        transition(identity, StaffStatus.ACTIVE, occurred_at=datetime(2026, 12, 11, 21))
    with pytest.raises(ValueError, match="actor_id is required"):
        transition(identity, StaffStatus.ACTIVE, actor_id=" ")


def test_identity_requires_venue_scope():
    identity = StaffIdentity("staff-demo-1", " ", StaffStatus.INVITED)
    with pytest.raises(ValueError, match="staff and venue scope are required"):
        transition(identity, StaffStatus.ACTIVE)
