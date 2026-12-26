from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.punch_event_validation import Punch, validate_kiosk_punch

NOW = datetime(2026, 12, 19, 14, tzinfo=timezone.utc)


def punch(**changes):
    values = dict(event_id="e2", venue_id="v1", staff_id="s1", shift_id="sh1",
                  kind="in", occurred_at=NOW, device_id="kiosk-1")
    values.update(changes)
    return Punch(**values)


def validate(candidate, existing=(), **kwargs):
    return validate_kiosk_punch(candidate, existing, expected_venue_id="v1",
                                registered_device_ids={"kiosk-1"}, now=NOW, **kwargs)


def test_accepts_first_kiosk_clock_in():
    result = validate(punch())
    assert result.accepted and not result.duplicate


def test_exact_replay_is_idempotent_but_id_collision_is_rejected():
    event = punch()
    assert validate(event, [event]).duplicate
    assert validate(punch(kind="out"), [event]).reason == "event_id_collision"


def test_rejects_unregistered_device_and_cross_venue():
    assert validate(punch(device_id="unknown")).reason == "unregistered_kiosk"
    assert validate(punch(venue_id="v2")).reason == "venue_mismatch"


def test_rejects_future_timestamp_beyond_skew():
    assert validate(punch(occurred_at=NOW + timedelta(minutes=3))).reason == "timestamp_in_future"


def test_enforces_in_out_transition_and_monotonic_time():
    started = punch()
    assert validate(punch(event_id="e3", kind="out", occurred_at=NOW + timedelta(minutes=1)),
                    [started]).accepted
    assert validate(punch(event_id="e4", kind="in", occurred_at=NOW + timedelta(minutes=1)),
                    [started]).reason == "invalid_transition"
    assert validate(punch(event_id="e5", kind="out", occurred_at=NOW - timedelta(minutes=1)),
                    [started]).reason == "out_of_order_event"


def test_same_instant_conflict_fails_closed():
    started = punch()
    candidate = punch(event_id="e3", kind="out")
    assert validate(candidate, [started]).reason == "same_instant_conflict"


def test_requires_aware_timestamps_and_bounded_skew():
    with pytest.raises(ValueError, match="timezone-aware"):
        validate(punch(occurred_at=datetime(2026, 12, 19, 14)))
    with pytest.raises(ValueError, match="outside policy"):
        validate(punch(), allowed_clock_skew_seconds=9999)
