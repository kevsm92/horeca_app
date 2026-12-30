from horeca_ops.station_availability import StationAvailability
from horeca_ops.station_availability_targets import assess_station_availability_targets


def row(*, station="kitchen", scheduled=3, clocked=2, on_break=1, available=1, complete=True):
    return StationAvailability(
        station_id=station,
        scheduled_staff=scheduled,
        clocked_in_staff=clocked,
        on_break_staff=on_break,
        available_staff=available,
        break_state_available=complete,
    )


def test_target_gap_uses_available_not_merely_clocked_in_staff():
    result = assess_station_availability_targets(
        availability=(row(),), required_staff_by_station={"kitchen": 2}
    )[0]
    assert result.scheduled_gap == 0
    assert result.clocked_in_staff == 2
    assert result.available_staff == 1
    assert result.available_gap == 1
    assert result.status == "below_target"


def test_incomplete_break_history_produces_unknown_not_zero_or_healthy():
    result = assess_station_availability_targets(
        availability=(row(on_break=None, available=None, complete=False),),
        required_staff_by_station={"kitchen": 2},
    )[0]
    assert result.available_staff is None
    assert result.available_gap is None
    assert result.status == "unknown"


def test_missing_break_source_with_no_clocked_staff_is_known_zero():
    result = assess_station_availability_targets(
        availability=(row(scheduled=2, clocked=0, on_break=0, available=0, complete=False),),
        required_staff_by_station={"kitchen": 1},
    )[0]
    assert result.available_staff == 0
    assert result.available_gap == 1
    assert result.status == "below_target"


def test_verified_empty_station_is_a_real_zero_gap_assessment():
    result = assess_station_availability_targets(
        availability=(), required_staff_by_station={"bar": 1}
    )[0]
    assert (result.scheduled_staff, result.clocked_in_staff, result.available_staff) == (0, 0, 0)
    assert result.available_gap == 1
    assert result.status == "below_target"


def test_unavailable_projection_remains_unavailable():
    assert assess_station_availability_targets(
        availability=None, required_staff_by_station={"kitchen": 2}
    ) is None


def test_observed_station_without_target_does_not_invent_requirement():
    result = assess_station_availability_targets(
        availability=(row(available=2, on_break=0),), required_staff_by_station={}
    )[0]
    assert result.required_staff == 0
    assert result.available_gap == 0
    assert result.status == "at_or_above_target"


def test_rejects_duplicate_station_rows():
    import pytest
    with pytest.raises(ValueError, match="at most one row"):
        assess_station_availability_targets(
            availability=(row(), row()), required_staff_by_station={}
        )


def test_rejects_non_reconciling_break_counts():
    import pytest
    with pytest.raises(ValueError, match="must reconcile"):
        assess_station_availability_targets(
            availability=(row(on_break=0, available=1),),
            required_staff_by_station={},
        )


def test_rejects_boolean_and_negative_targets():
    import pytest
    for target in (True, -1):
        with pytest.raises(ValueError, match="non-negative integers"):
            assess_station_availability_targets(
                availability=(), required_staff_by_station={"kitchen": target}
            )


def test_rejects_inconsistent_completeness_flag():
    import pytest
    with pytest.raises(ValueError, match="incomplete break source"):
        assess_station_availability_targets(
            availability=(row(complete=False),), required_staff_by_station={}
        )


def test_break_adjusted_projection_flows_into_station_target_gap():
    from datetime import datetime, timedelta, timezone
    from horeca_ops.break_events import BreakEvent, reduce_break_events
    from horeca_ops.station_availability import aggregate_station_availability
    from horeca_ops.station_coverage import ShiftCoverageRecord

    now = datetime(2026, 12, 30, 8, tzinfo=timezone.utc)
    records = tuple(
        ShiftCoverageRecord(
            staff_id=staff, venue_id="v1", station_id="kitchen",
            starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1),
            clocked_in_at=now - timedelta(minutes=10), shift_id=f"shift-{staff}",
        )
        for staff in ("s1", "s2")
    )
    events = (BreakEvent(
        event_id="break-start-1", venue_id="v1", staff_id="s1",
        shift_id="shift-s1", kind="START", occurred_at=now - timedelta(minutes=5),
        actor_id="synthetic-kiosk", source="kiosk",
    ),)
    state = reduce_break_events(
        events=events, server_venue_id="v1", staff_id="s1", shift_id="shift-s1"
    )
    projection = aggregate_station_availability(
        records=records, break_states=(state,), server_venue_id="v1", at=now
    )
    assessment = assess_station_availability_targets(
        availability=projection, required_staff_by_station={"kitchen": 2}
    )[0]

    assert (assessment.scheduled_staff, assessment.clocked_in_staff) == (2, 2)
    assert (assessment.on_break_staff, assessment.available_staff) == (1, 1)
    assert assessment.available_gap == 1
    assert assessment.status == "below_target"


def test_missing_break_source_keeps_station_target_gap_unknown_end_to_end():
    from datetime import datetime, timedelta, timezone
    from horeca_ops.station_availability import aggregate_station_availability
    from horeca_ops.station_coverage import ShiftCoverageRecord

    now = datetime(2026, 12, 30, 8, tzinfo=timezone.utc)
    record = ShiftCoverageRecord(
        staff_id="s1", venue_id="v1", station_id="kitchen",
        starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1),
        clocked_in_at=now - timedelta(minutes=10), shift_id="shift-s1",
    )
    projection = aggregate_station_availability(
        records=(record,), break_states=None, server_venue_id="v1", at=now
    )
    assessment = assess_station_availability_targets(
        availability=projection, required_staff_by_station={"kitchen": 1}
    )[0]

    assert assessment.available_staff is None
    assert assessment.available_gap is None
    assert assessment.status == "unknown"
