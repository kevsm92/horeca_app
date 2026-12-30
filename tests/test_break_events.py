from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.break_events import BreakEvent, reduce_break_events

T0 = datetime(2026, 12, 30, 8, 0, tzinfo=timezone.utc)


def event(event_id, kind, minutes, **overrides):
    values = dict(event_id=event_id, venue_id="venue-a", staff_id="staff-1",
                  shift_id="shift-1", kind=kind, occurred_at=T0 + timedelta(minutes=minutes),
                  actor_id="kiosk-1", source="kiosk")
    values.update(overrides)
    return BreakEvent(**values)


def reduce(events, **overrides):
    values = dict(events=events, server_venue_id="venue-a", staff_id="staff-1", shift_id="shift-1")
    values.update(overrides)
    return reduce_break_events(**values)


def test_open_break_is_distinct_from_completed_duration():
    state = reduce([event("start-1", "START", 30)])
    assert state.is_open and state.started_at == T0 + timedelta(minutes=30)
    assert state.total_completed == timedelta(0)


def test_completed_break_duration_is_accumulated():
    state = reduce([event("start-1", "START", 30), event("end-1", "END", 50)])
    assert not state.is_open
    assert state.ended_at == T0 + timedelta(minutes=50)
    assert state.total_completed == timedelta(minutes=20)


def test_exact_duplicate_event_is_idempotent():
    start = event("start-1", "START", 30)
    state = reduce([start, start])
    assert state.is_open and state.accepted_event_ids == ("start-1",)


def test_reused_event_id_with_different_payload_is_rejected():
    with pytest.raises(ValueError, match="reused with different"):
        reduce([event("same", "START", 30), event("same", "START", 31)])


def test_end_without_start_and_duplicate_start_are_rejected():
    with pytest.raises(ValueError, match="requires an open break"):
        reduce([event("end-1", "END", 30)])
    with pytest.raises(ValueError, match="no currently open break"):
        reduce([event("s1", "START", 10), event("s2", "START", 20)])


def test_end_must_follow_start():
    with pytest.raises(ValueError, match="later than START"):
        reduce([event("s1", "START", 30), event("e1", "END", 30)])


def test_foreign_venue_events_are_ignored():
    foreign = event("foreign", "START", 10, venue_id="venue-b")
    state = reduce([foreign])
    assert not state.is_open and state.accepted_event_ids == ()


def test_other_staff_or_shift_events_are_ignored():
    state = reduce([event("other", "START", 10, staff_id="staff-2")])
    assert not state.is_open


def test_naive_timestamp_is_rejected():
    with pytest.raises(ValueError, match="occurred_at must be timezone-aware"):
        reduce([event("s1", "START", 10, occurred_at=datetime(2026, 12, 30, 8, 10))])


def test_invalid_kind_or_source_is_rejected():
    with pytest.raises(ValueError, match="kind"):
        reduce([event("x", "PAUSE", 1)])
    with pytest.raises(ValueError, match="source"):
        reduce([event("x", "START", 1, source="mobile")])
