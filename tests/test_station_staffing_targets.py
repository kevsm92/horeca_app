import pytest
from horeca_ops.station_coverage import StationCoverage
from horeca_ops.station_staffing_targets import assess_station_staffing

def test_reports_scheduled_and_actual_gaps_separately():
    result = assess_station_staffing(coverage=(StationCoverage("kitchen", 3, 1),), required_staff_by_station={"kitchen": 2})
    assert result[0].scheduled_gap == 0
    assert result[0].present_gap == 1
    assert result[0].status == "below_target"

def test_target_only_station_is_zero_observed_not_omitted():
    row = assess_station_staffing(coverage=(), required_staff_by_station={"bar": 1})[0]
    assert (row.scheduled_staff, row.actually_present_staff, row.present_gap) == (0, 0, 1)

def test_unknown_target_is_not_invented_for_observed_station():
    row = assess_station_staffing(coverage=(StationCoverage("kitchen", 2, 2),), required_staff_by_station={})[0]
    assert row.required_staff == 0 and row.status == "at_or_above_target"

def test_unavailable_coverage_stays_unavailable():
    assert assess_station_staffing(coverage=None, required_staff_by_station={"kitchen": 2}) is None

def test_rejects_bool_and_negative_targets():
    for target in (True, -1, 1.5):
        with pytest.raises(ValueError, match="non-negative integers"):
            assess_station_staffing(coverage=(), required_staff_by_station={"kitchen": target})

def test_rejects_duplicate_station_rows_and_present_over_schedule():
    with pytest.raises(ValueError, match="at most one row"):
        assess_station_staffing(coverage=(StationCoverage("k", 1, 1), StationCoverage("k", 1, 0)), required_staff_by_station={})
    with pytest.raises(ValueError, match="cannot exceed scheduled"):
        assess_station_staffing(coverage=(StationCoverage("k", 0, 1),), required_staff_by_station={})

def test_rejects_invalid_counts():
    with pytest.raises(ValueError, match="non-negative integers"):
        assess_station_staffing(coverage=(StationCoverage("k", -1, 0),), required_staff_by_station={})
