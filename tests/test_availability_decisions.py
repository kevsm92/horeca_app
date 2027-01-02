from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone

import pytest

from horeca_ops.availability_decisions import (
    decide_availability_exception,
    withdraw_availability_exception,
)
from horeca_ops.dated_availability import (
    AvailabilityKind,
    DecisionCode,
    DatedAvailabilityException,
    ExceptionStatus,
)

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)


def request(**changes):
    values = dict(
        request_id="request-a",
        venue_id="venue-a",
        staff_id="staff-a",
        start_date=date(2027, 1, 4),
        end_date=date(2027, 1, 4),
        availability_kind=AvailabilityKind.UNAVAILABLE,
        venue_timezone="Europe/Brussels",
        created_at=NOW,
        updated_at=NOW,
        local_start=time(9),
        local_end=time(12),
    )
    values.update(changes)
    return DatedAvailabilityException(**values)


def decide(item, **changes):
    values = dict(
        actor_id="manager-a",
        server_venue_id="venue-a",
        decision=ExceptionStatus.APPROVED,
        decision_code=DecisionCode.COVERAGE_CONFLICT,
        decided_at=NOW + timedelta(minutes=1),
        actor_has_manager_capability=True,
        is_self_review=False,
    )
    values.update(changes)
    return decide_availability_exception(item, **values)


def test_manager_decision_is_explicit_and_does_not_mutate_request():
    pending = request()
    approved = decide(pending)
    assert pending.status is ExceptionStatus.PENDING
    assert approved.status is ExceptionStatus.APPROVED
    assert approved.decision_actor_id == "manager-a"
    assert approved.decision_at == approved.updated_at
    assert approved.decision_note_code is DecisionCode.COVERAGE_CONFLICT


def test_rejection_requires_constrained_reason_and_is_not_silently_approved():
    rejected = decide(request(), decision=ExceptionStatus.REJECTED,
                      decision_code=DecisionCode.POLICY_REVIEW)
    assert rejected.status is ExceptionStatus.REJECTED
    assert rejected.decision_note_code is DecisionCode.POLICY_REVIEW


@pytest.mark.parametrize("changes", [
    {"server_venue_id": "venue-b"},
    {"actor_has_manager_capability": False},
    {"is_self_review": True},
])
def test_decision_rejects_wrong_venue_or_non_independent_reviewer(changes):
    with pytest.raises(PermissionError):
        decide(request(), **changes)


def test_decision_rejects_terminal_request_invalid_action_and_missing_reason():
    with pytest.raises(ValueError, match="only pending"):
        decide(request(status=ExceptionStatus.WITHDRAWN))
    with pytest.raises(ValueError, match="APPROVED or REJECTED"):
        decide(request(), decision=ExceptionStatus.WITHDRAWN)
    with pytest.raises(ValueError, match="constrained"):
        decide(request(), decision_code="free text")


def test_decision_rejects_backdated_or_naive_timestamp():
    with pytest.raises(ValueError, match="must not precede"):
        decide(request(), decided_at=NOW - timedelta(seconds=1))
    with pytest.raises(ValueError, match="timezone-aware"):
        decide(request(), decided_at=datetime(2027, 1, 1, 12, 1))


def test_employee_can_withdraw_only_own_pending_request():
    pending = request()
    withdrawn = withdraw_availability_exception(
        pending, actor_staff_id="staff-a", actor_venue_id="venue-a",
        withdrawn_at=NOW + timedelta(minutes=2),
    )
    assert pending.status is ExceptionStatus.PENDING
    assert withdrawn.status is ExceptionStatus.WITHDRAWN
    assert withdrawn.updated_at == NOW + timedelta(minutes=2)


@pytest.mark.parametrize("staff,venue", [
    ("staff-b", "venue-a"),
    ("staff-a", "venue-b"),
])
def test_withdrawal_rejects_other_employee_or_venue(staff, venue):
    with pytest.raises(PermissionError):
        withdraw_availability_exception(
            request(), actor_staff_id=staff, actor_venue_id=venue,
            withdrawn_at=NOW + timedelta(minutes=2),
        )


def test_withdrawal_rejects_terminal_and_backdated_requests():
    with pytest.raises(ValueError, match="only pending"):
        withdraw_availability_exception(
            request(status=ExceptionStatus.APPROVED,
                    decision_actor_id="manager-a", decision_at=NOW,
                    decision_note_code=DecisionCode.OPERATIONAL_NEED),
            actor_staff_id="staff-a", actor_venue_id="venue-a",
            withdrawn_at=NOW + timedelta(minutes=2),
        )
    with pytest.raises(ValueError, match="must not precede"):
        withdraw_availability_exception(
            request(), actor_staff_id="staff-a", actor_venue_id="venue-a",
            withdrawn_at=NOW - timedelta(seconds=1),
        )
