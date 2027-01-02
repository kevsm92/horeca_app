from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from employee_work_time_summary import employee_work_time_read

T0 = datetime(2027, 1, 2, 8, tzinfo=timezone.utc)
PRINCIPAL = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-1")


def event(event_id, kind, minutes, **changes):
    row = {
        "event_id": event_id, "venue_id": "venue-a", "staff_id": "staff-1",
        "shift_id": "shift-1", "event_type": kind,
        "occurred_at": T0 + timedelta(minutes=minutes),
        "recorded_at": T0 + timedelta(minutes=minutes, seconds=2),
    }
    row.update(changes)
    return row


def read(events, **changes):
    args = dict(
        principal=PRINCIPAL, events=events, adjustments=[], decisions=[],
        start_at=T0, end_at=T0 + timedelta(days=1), generated_at=T0 + timedelta(hours=12),
    )
    args.update(changes)
    return employee_work_time_read(**args)


def test_completed_interval_reports_actual_duration_without_break_deduction():
    result = read([event("in", "clock_in", 0), event("out", "clock_out", 240)])
    assert result["completed_recorded_seconds"] == 14400
    assert result["intervals"][0]["status"] == "completed"


def test_open_interval_is_not_given_an_inferred_clock_out():
    result = read([event("in", "clock_in", 0)])
    assert result["intervals"][0]["ended_at"] is None
    assert result["intervals"][0]["duration_seconds"] is None
    assert result["open_interval_count"] == 1


def test_foreign_tenant_and_employee_events_are_not_disclosed():
    result = read([
        event("own", "clock_in", 0),
        event("foreign", "clock_in", 1, venue_id="venue-b"),
        event("other", "clock_in", 2, staff_id="staff-2"),
    ])
    assert [x["clock_in_event_id"] for x in result["intervals"]] == ["own"]


def test_invalid_clock_sequences_fail_closed():
    with pytest.raises(ValueError, match="without an active"):
        read([event("out", "clock_out", 1)])
    with pytest.raises(ValueError, match="already active"):
        read([event("in1", "clock_in", 0), event("in2", "clock_in", 1)])


def test_approved_correction_is_used_without_rewriting_source_event():
    original = event("in", "clock_in", 0)
    adjustment = {
        "venue_id": "venue-a", "staff_id": "staff-1", "original_event_id": "in",
        "request_id": "request-1", "decision_id": "decision-1",
        "corrected_at": T0 + timedelta(minutes=15),
    }
    decision = {
        "decision_id": "decision-1", "request_id": "request-1",
        "venue_id": "venue-a", "decision": "approved",
    }
    result = read([original, event("out", "clock_out", 120)],
                  adjustments=[adjustment], decisions=[decision])
    assert result["intervals"][0]["started_at"] == (T0 + timedelta(minutes=15)).isoformat()
    assert result["intervals"][0]["correction_status"] == "approved"
    assert original["occurred_at"] == T0


def test_unapproved_correction_is_rejected():
    adjustment = {
        "venue_id": "venue-a", "staff_id": "staff-1", "original_event_id": "in",
        "request_id": "request-1", "decision_id": "decision-1",
        "corrected_at": T0 + timedelta(minutes=10),
    }
    with pytest.raises(ValueError, match="manager approval"):
        read([event("in", "clock_in", 0)], adjustments=[adjustment], decisions=[])


def test_authentication_and_bounded_window_are_required():
    with pytest.raises(PermissionError, match="authentication"):
        read([], principal=SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-1"))
    with pytest.raises(ValueError, match="at most 93 days"):
        read([], end_at=T0 + timedelta(days=94))


def test_naive_event_timestamp_is_rejected():
    row = event("in", "clock_in", 0, occurred_at=datetime(2027, 1, 2, 8))
    with pytest.raises(ValueError, match="timezone-aware"):
        read([row])
