from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

import pytest

from staff_handover import create_handover, acknowledge_handover

NOW = datetime(2026, 12, 30, 17, 0, tzinfo=timezone.utc)
MANAGER = SimpleNamespace(authenticated=True, role="manager", status="ACTIVE", venue_id="venue-demo")
INCOMING = SimpleNamespace(authenticated=True, role="staff", status="ACTIVE", venue_id="venue-demo", staff_id="staff-in")


def make_handover(**overrides):
    values = dict(principal=MANAGER, handover_id="handover-1", station_id="bar",
                  outgoing_staff_id="staff-out", incoming_staff_id="staff-in",
                  outgoing_shift_id="shift-out", incoming_shift_id="shift-in",
                  pending_task_ids=["task-clean", "task-restock"], created_at=NOW)
    values.update(overrides)
    return create_handover(**values)


def test_manager_can_prepare_minimal_venue_scoped_handover():
    h = make_handover()
    assert h.venue_id == "venue-demo"
    assert h.pending_task_ids == ("task-clean", "task-restock")
    assert h.status == "pending" and h.acknowledged_at is None


def test_only_authenticated_manager_or_owner_can_create():
    for principal in [SimpleNamespace(authenticated=False, role="manager", status="ACTIVE", venue_id="venue-demo"),
                      SimpleNamespace(authenticated=True, role="staff", status="ACTIVE", venue_id="venue-demo"),
                      SimpleNamespace(authenticated=True, role="manager", status="SUSPENDED", venue_id="venue-demo")]:
        with pytest.raises(PermissionError):
            make_handover(principal=principal)


def test_handover_requires_distinct_participants_and_unique_task_ids():
    with pytest.raises(ValueError, match="participants must be different"):
        make_handover(incoming_staff_id="staff-out")
    with pytest.raises(ValueError, match="duplicate pending task ID"):
        make_handover(pending_task_ids=["task-1", "task-1"])


def test_handover_rejects_naive_time_and_malformed_task_ids():
    with pytest.raises(ValueError, match="timezone-aware"):
        make_handover(created_at=datetime(2026, 12, 30, 17))
    with pytest.raises(ValueError, match="non-empty strings"):
        make_handover(pending_task_ids=["task-1", " "])


def test_only_named_incoming_staff_can_acknowledge_in_same_venue():
    h = make_handover()
    other = SimpleNamespace(authenticated=True, role="staff", status="ACTIVE", venue_id="venue-demo", staff_id="staff-other")
    foreign = SimpleNamespace(authenticated=True, role="staff", status="ACTIVE", venue_id="venue-other", staff_id="staff-in")
    inactive = SimpleNamespace(authenticated=True, role="staff", status="OFFBOARDED", venue_id="venue-demo", staff_id="staff-in")
    with pytest.raises(PermissionError):
        acknowledge_handover(principal=other, handover=h, acknowledged_at=NOW)
    with pytest.raises(PermissionError):
        acknowledge_handover(principal=foreign, handover=h, acknowledged_at=NOW)
    with pytest.raises(PermissionError):
        acknowledge_handover(principal=inactive, handover=h, acknowledged_at=NOW)


def test_acknowledgement_is_immutable_and_cannot_be_backdated_or_replayed():
    h = make_handover()
    with pytest.raises(ValueError, match="cannot precede"):
        acknowledge_handover(principal=INCOMING, handover=h, acknowledged_at=NOW - timedelta(seconds=1))
    updated = acknowledge_handover(principal=INCOMING, handover=h, acknowledged_at=NOW + timedelta(minutes=1))
    assert h.status == "pending" and h.acknowledged_at is None
    assert updated.status == "acknowledged" and updated.acknowledged_at == NOW + timedelta(minutes=1)
    with pytest.raises(ValueError, match="not pending"):
        acknowledge_handover(principal=INCOMING, handover=updated, acknowledged_at=NOW + timedelta(minutes=2))
