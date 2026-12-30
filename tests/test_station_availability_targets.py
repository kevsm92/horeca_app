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
