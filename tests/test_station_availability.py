from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.break_events import BreakState
from horeca_ops.station_availability import aggregate_station_availability
from horeca_ops.station_coverage import ShiftCoverageRecord

NOW = datetime(2026, 12, 30, 8, tzinfo=timezone.utc)


def record(*, staff="s1", shift="sh1", station="kitchen", clocked=True, venue="v1"):
    return ShiftCoverageRecord(
        staff_id=staff, venue_id=venue, station_id=station,
        starts_at=NOW - timedelta(hours=1), ends_at=NOW + timedelta(hours=1),
        clocked_in_at=NOW - timedelta(minutes=10) if clocked else None,
        clocked_out_at=None, shift_id=shift,
    )


def state(*, staff="s1", shift="sh1", venue="v1", opened=True):
    return BreakState(
        venue_id=venue, staff_id=staff, shift_id=shift, is_open=opened,
        started_at=NOW - timedelta(minutes=5) if opened else None,
        ended_at=None if opened else NOW - timedelta(minutes=1),
        total_completed=timedelta(0), accepted_event_ids=("event-1",),
    )


def aggregate(records, states):
    return aggregate_station_availability(
        records=records, break_states=states, server_venue_id="v1", at=NOW
    )


def test_open_break_removes_availability_but_preserves_clocked_in_presence():
    row = aggregate([record()], [state()])[0]
    assert (row.scheduled_staff, row.clocked_in_staff) == (1, 1)
    assert (row.on_break_staff, row.available_staff) == (1, 0)
    assert row.break_state_available is True


def test_completed_break_restores_availability():
    row = aggregate([record()], [state(opened=False)])[0]
    assert (row.clocked_in_staff, row.on_break_staff, row.available_staff) == (1, 0, 1)


def test_empty_verified_break_source_is_not_the_same_as_missing_source():
    complete = aggregate([record()], [])
    missing = aggregate_station_availability(
        records=[record()], break_states=None, server_venue_id="v1", at=NOW
    )
    assert complete[0].available_staff == 1
    assert missing[0].available_staff is None
    assert missing[0].on_break_staff is None
    assert missing[0].break_state_available is False


def test_missing_break_source_with_no_clocked_staff_has_zero_available():
    row = aggregate_station_availability(
        records=[record(clocked=False)], break_states=None, server_venue_id="v1", at=NOW
    )[0]
    assert row.clocked_in_staff == 0
    assert row.available_staff == 0
    assert row.break_state_available is False


def test_break_for_other_shift_or_venue_does_not_change_station():
    row = aggregate([record()], [state(shift="other"), state(venue="v2")])[0]
    assert (row.on_break_staff, row.available_staff) == (0, 1)


def test_staff_is_counted_once_per_station_even_with_duplicate_rows():
    row = aggregate([record(), record()], [state()])[0]
    assert (row.scheduled_staff, row.clocked_in_staff, row.on_break_staff) == (1, 1, 1)


def test_same_worker_on_two_stations_is_station_local():
    rows = aggregate([record(station="bar"), record(station="kitchen")], [state()])
    assert [(r.station_id, r.available_staff) for r in rows] == [("bar", 0), ("kitchen", 0)]


def test_conflicting_break_states_fail_closed():
    with pytest.raises(ValueError, match="conflicting break states"):
        aggregate([record()], [state(), state(opened=False)])


def test_foreign_venue_shift_is_not_counted():
    assert aggregate([record(venue="v2")], []) == ()


def test_naive_aggregation_instant_is_rejected():
    with pytest.raises(ValueError, match="at must be timezone-aware"):
        aggregate_station_availability(
            records=[], break_states=[], server_venue_id="v1", at=datetime(2026, 12, 30)
        )


def test_complete_break_source_requires_shift_identity():
    incomplete = ShiftCoverageRecord(
        staff_id="s1", venue_id="v1", station_id="kitchen",
        starts_at=NOW - timedelta(hours=1), ends_at=NOW + timedelta(hours=1),
        clocked_in_at=NOW - timedelta(minutes=10),
    )
    with pytest.raises(ValueError, match="shift_id is required"):
        aggregate([incomplete], [])
