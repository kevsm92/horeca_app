from dataclasses import replace
from datetime import date, datetime, time, timezone

import pytest

from horeca_ops.dated_availability import (
    AvailabilityKind,
    DecisionCode,
    DatedAvailabilityException,
    ExceptionStatus,
)


CREATED = datetime(2026, 12, 31, 10, 0, tzinfo=timezone.utc)
UPDATED = datetime(2026, 12, 31, 10, 0, tzinfo=timezone.utc)


def request(**changes):
    values = dict(
        request_id="request-a",
        venue_id="venue-a",
        staff_id="staff-a",
        start_date=date(2027, 1, 2),
        end_date=date(2027, 1, 3),
        availability_kind=AvailabilityKind.UNAVAILABLE,
        venue_timezone="Europe/Brussels",
        created_at=CREATED,
        updated_at=UPDATED,
    )
    values.update(changes)
    return DatedAvailabilityException(**values)


def test_accepts_full_day_and_partial_day_requests():
    full_day = request()
    partial = request(local_start=time(9), local_end=time(12))
    assert full_day.status is ExceptionStatus.PENDING
    assert partial.local_start == time(9)


def test_date_range_is_inclusive_and_rejects_reversed_or_datetime_values():
    assert request(start_date=date(2027, 1, 3), end_date=date(2027, 1, 3))
    with pytest.raises(ValueError, match="must not precede"):
        request(start_date=date(2027, 1, 4), end_date=date(2027, 1, 3))
    with pytest.raises(ValueError, match="calendar dates"):
        request(start_date=datetime(2027, 1, 2, tzinfo=timezone.utc))


@pytest.mark.parametrize("changes", [
    {"local_start": time(9)},
    {"local_start": time(12), "local_end": time(9)},
    {"local_start": time(9, tzinfo=timezone.utc), "local_end": time(10)},
])
def test_rejects_incomplete_reversed_or_offset_local_intervals(changes):
    with pytest.raises(ValueError):
        request(**changes)


def test_rejects_unknown_timezone_and_naive_or_reversed_audit_instants():
    with pytest.raises(ValueError, match="unknown venue"):
        request(venue_timezone="Mars/Olympus")
    with pytest.raises(ValueError, match="timezone-aware"):
        request(created_at=datetime(2026, 12, 31, 10))
    with pytest.raises(ValueError, match="must not precede"):
        request(updated_at=datetime(2026, 12, 31, 9, tzinfo=timezone.utc))


def test_manager_decision_requires_actor_time_and_constrained_code():
    decided = request(
        status=ExceptionStatus.APPROVED,
        decision_actor_id="manager-a",
        decision_at=CREATED,
        decision_note_code=DecisionCode.OPERATIONAL_NEED,
    )
    assert decided.status is ExceptionStatus.APPROVED
    with pytest.raises(ValueError, match="requires actor"):
        request(status=ExceptionStatus.REJECTED)
    with pytest.raises(ValueError, match="constrained reason"):
        request(
            status=ExceptionStatus.REJECTED,
            decision_actor_id="manager-a",
            decision_at=CREATED,
            decision_note_code="personal narrative",
        )


def test_pending_request_cannot_smuggle_decision_fields():
    with pytest.raises(ValueError, match="non-decided"):
        request(decision_actor_id="manager-a")


def test_requires_stable_nonempty_identifiers_and_enum_values():
    with pytest.raises(ValueError, match="staff_id"):
        request(staff_id=" ")
    with pytest.raises(ValueError, match="availability_kind"):
        request(availability_kind="UNAVAILABLE")
    assert replace(request(), availability_kind=AvailabilityKind.AVAILABLE).availability_kind is AvailabilityKind.AVAILABLE
