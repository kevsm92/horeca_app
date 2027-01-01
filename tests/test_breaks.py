from dataclasses import replace
from datetime import datetime, timedelta, timezone
import pytest
from horeca_ops.breaks import BreakEvent, calculate_break_state
NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
def ev(i, action, at, **kw):
    d = dict(event_id=i, venue_id="v1", staff_id="s1", shift_id="sh1", action=action, occurred_at=at, recorded_at=at)
    d.update(kw)
    return BreakEvent(**d)
def state(events):
    return calculate_break_state(events=events, server_venue_id="v1", staff_id="s1", shift_id="sh1", as_of=NOW)
def test_no_events_is_not_on_break():
    assert state([]).on_break is False and state([]).completed_breaks == 0
def test_start_and_end_break():
    start, end = NOW-timedelta(hours=1), NOW-timedelta(minutes=30)
    result = state([ev("1", "start", start), ev("2", "end", end)])
    assert not result.on_break and result.completed_breaks == 1
def test_open_break_is_reported_without_fabricated_end():
    start = NOW-timedelta(minutes=10)
    result = state([ev("1", "start", start)])
    assert result.on_break and result.break_started_at == start
def test_duplicate_identical_event_is_idempotent():
    start = ev("1", "start", NOW-timedelta(minutes=10))
    assert state([start, start]).on_break
def test_conflicting_duplicate_id_fails():
    start = ev("1", "start", NOW-timedelta(minutes=10))
    with pytest.raises(ValueError, match="conflicting duplicate"):
        state([start, replace(start, action="end")])
def test_double_start_fails():
    with pytest.raises(ValueError, match="break already active"):
        state([ev("1", "start", NOW-timedelta(minutes=20)), ev("2", "start", NOW-timedelta(minutes=10))])
def test_end_without_start_fails():
    with pytest.raises(ValueError, match="without active"):
        state([ev("1", "end", NOW-timedelta(minutes=10))])
def test_end_must_follow_start():
    at = NOW-timedelta(minutes=10)
    with pytest.raises(ValueError, match="must follow"):
        state([ev("1", "start", at), ev("2", "end", at)])
def test_other_venue_staff_and_shift_are_excluded():
    foreign = ev("1", "start", NOW-timedelta(minutes=10), venue_id="v2")
    assert not state([foreign]).on_break
def test_future_and_naive_timestamps_fail():
    with pytest.raises(ValueError, match="future"):
        state([ev("1", "start", NOW+timedelta(seconds=1))])
    with pytest.raises(ValueError, match="timezone-aware"):
        state([ev("1", "start", datetime(2027, 1, 1, 11))])
def test_rejects_empty_identity():
    with pytest.raises(ValueError, match="staff_id"):
        calculate_break_state(events=[], server_venue_id="v1", staff_id=" ", shift_id="sh1", as_of=NOW)
