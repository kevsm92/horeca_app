from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.shift_swap import (
    ShiftSwapRequest,
    transition_shift_swap,
    validate_shift_swap_venue_scope,
    validate_swap_request,
)

T0 = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
BASE = ShiftSwapRequest("swap-1", "venue-demo", "shift-1", "staff-a", "staff-b", "REQUESTED", T0, T0)


def act(request, actor, role, action, minutes=1):
    return transition_shift_swap(request, actor_staff_id=actor, actor_role=role,
                                 action=action, occurred_at=T0 + timedelta(minutes=minutes))


def test_recipient_consent_then_manager_approval_is_required():
    accepted = act(BASE, "staff-b", "employee", "ACCEPT")
    assert accepted.status == "PEER_ACCEPTED"
    approved = act(accepted, "manager-1", "manager", "APPROVE", 2)
    assert approved.status == "APPROVED"
    assert approved.shift_id == BASE.shift_id


def test_manager_cannot_approve_before_recipient_accepts():
    with pytest.raises(ValueError, match="requires recipient acceptance"):
        act(BASE, "manager-1", "manager", "APPROVE")


def test_employee_cannot_perform_manager_review():
    accepted = act(BASE, "staff-b", "employee", "ACCEPT")
    with pytest.raises(PermissionError, match="manager role"):
        act(accepted, "staff-c", "employee", "APPROVE", 2)


def test_only_invited_recipient_can_accept():
    with pytest.raises(ValueError, match="invited recipient"):
        act(BASE, "staff-c", "employee", "ACCEPT")


def test_requester_can_cancel_before_final_review():
    assert act(BASE, "staff-a", "employee", "CANCEL").status == "CANCELLED"
    accepted = act(BASE, "staff-b", "employee", "ACCEPT")
    assert act(accepted, "staff-a", "employee", "CANCEL", 2).status == "CANCELLED"


def test_final_states_cannot_be_reopened_or_cancelled():
    accepted = act(BASE, "staff-b", "employee", "ACCEPT")
    approved = act(accepted, "manager-1", "manager", "APPROVE", 2)
    with pytest.raises(ValueError):
        act(approved, "staff-a", "employee", "CANCEL", 3)
    with pytest.raises(ValueError):
        act(approved, "staff-b", "employee", "ACCEPT", 3)


def test_rejection_is_an_explicit_manager_decision():
    accepted = act(BASE, "staff-b", "employee", "ACCEPT")
    assert act(accepted, "manager-1", "manager", "REJECT", 2).status == "REJECTED"


def test_rejects_naive_or_backdated_transition():
    with pytest.raises(ValueError, match="timezone-aware"):
        transition_shift_swap(BASE, actor_staff_id="staff-b", actor_role="employee",
                              action="ACCEPT", occurred_at=datetime(2026, 12, 28, 13))
    with pytest.raises(ValueError, match="must not precede"):
        act(BASE, "staff-b", "employee", "ACCEPT", -1)


def test_rejects_same_staff_and_invalid_scope():
    with pytest.raises(ValueError, match="different staff"):
        validate_swap_request(replace(BASE, recipient_staff_id="staff-a"))
    with pytest.raises(ValueError, match="venue_id"):
        validate_swap_request(replace(BASE, venue_id=" "))


def test_venue_scope_accepts_only_trusted_same_venue_participants():
    validate_shift_swap_venue_scope(
        BASE, shift_venue_id="venue-demo", venue_staff_ids={"staff-a", "staff-b", "staff-c"}
    )


def test_venue_scope_rejects_shift_from_another_venue():
    with pytest.raises(PermissionError, match="shift does not belong"):
        validate_shift_swap_venue_scope(
            BASE, shift_venue_id="venue-other", venue_staff_ids={"staff-a", "staff-b"}
        )


def test_venue_scope_rejects_participant_outside_venue():
    with pytest.raises(PermissionError, match="both shift-swap participants"):
        validate_shift_swap_venue_scope(
            BASE, shift_venue_id="venue-demo", venue_staff_ids={"staff-a"}
        )


def test_venue_scope_rejects_untrusted_membership_input():
    with pytest.raises(TypeError, match="trusted set"):
        validate_shift_swap_venue_scope(
            BASE, shift_venue_id="venue-demo", venue_staff_ids=["staff-a", "staff-b"]
        )
