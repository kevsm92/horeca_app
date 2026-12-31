from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.break_tracking import BreakEvent, start_break_event, end_break_event

NOW = datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc)


def start(events=(), **overrides):
    args = dict(events=events, event_id="b1", venue_id="v1", staff_id="s1",
                actor_id="kiosk-1", occurred_at=NOW, server_venue_id="v1")
    args.update(overrides)
    return start_break_event(**args)


def finish(events, **overrides):
    args = dict(events=events, start_event_id="b1", event_id="b1:end",
                venue_id="v1", staff_id="s1", actor_id="kiosk-1",
                occurred_at=NOW + timedelta(minutes=15), server_venue_id="v1")
    args.update(overrides)
    return end_break_event(**args)


def test_start_and_end_are_separate_append_only_events():
    began = start()
    ended = finish([began])
    assert began.kind == "START"
    assert ended.kind == "END"
    assert began.occurred_at == NOW


def test_second_open_break_is_rejected():
    with pytest.raises(ValueError, match="already has an open break"):
        start([start()], event_id="b2")


def test_end_requires_matching_open_break():
    with pytest.raises(ValueError, match="not open"):
        finish([])


def test_end_must_be_later_than_start():
    with pytest.raises(ValueError, match="must follow"):
        finish([start()], occurred_at=NOW)


def test_foreign_venue_is_denied():
    with pytest.raises(PermissionError):
        start(venue_id="v2")


def test_foreign_staff_break_does_not_close_or_block_current_staff():
    foreign = BreakEvent("other", "v1", "s2", "kiosk-1", "START", NOW)
    assert start([foreign]).staff_id == "s1"


def test_duplicate_event_id_is_rejected():
    with pytest.raises(ValueError, match="duplicate event_id"):
        start([start()])


def test_naive_timestamp_is_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        start(occurred_at=datetime(2026, 12, 30, 10))


def test_end_event_id_must_retain_its_start_reference():
    with pytest.raises(ValueError, match="start_event_id"):
        finish([start()], event_id="unrelated-end-id")


def test_out_of_order_history_is_rejected_even_when_break_is_closed():
    first = start()
    ended = finish([first])
    with pytest.raises(ValueError, match="history must be chronological"):
        start([first, ended], event_id="b2", occurred_at=NOW + timedelta(minutes=5))
