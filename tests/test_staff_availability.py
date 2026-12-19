from datetime import time, timezone
import pytest

from horeca_ops.staff_availability import AvailabilityWindow, validate_weekly_availability


def w(day, start, end):
    return AvailabilityWindow(day, time.fromisoformat(start), time.fromisoformat(end))


def test_sorts_windows_and_keeps_adjacent_boundaries_valid():
    result = validate_weekly_availability([w(1, "14:00", "18:00"), w(0, "09:00", "12:00"), w(1, "09:00", "14:00")])
    assert [(x.weekday, x.start.isoformat(), x.end.isoformat()) for x in result] == [
        (0, "09:00:00", "12:00:00"), (1, "09:00:00", "14:00:00"), (1, "14:00:00", "18:00:00")
    ]
    assert isinstance(result, tuple)


@pytest.mark.parametrize("day", [-1, 7, True, 1.5])
def test_rejects_invalid_weekday(day):
    with pytest.raises(ValueError, match="weekday"):
        AvailabilityWindow(day, time(9), time(10))


def test_rejects_zero_length_and_overnight_windows():
    with pytest.raises(ValueError, match="end after"):
        w(2, "09:00", "09:00")
    with pytest.raises(ValueError, match="end after"):
        w(2, "22:00", "06:00")


def test_rejects_timezone_aware_wall_clock_times():
    with pytest.raises(ValueError, match="without timezone offsets"):
        AvailabilityWindow(0, time(9, tzinfo=timezone.utc), time(10))


def test_rejects_overlaps_but_allows_other_days():
    with pytest.raises(ValueError, match="must not overlap"):
        validate_weekly_availability([w(3, "09:00", "12:00"), w(3, "11:59", "13:00")])
    assert len(validate_weekly_availability([w(3, "09:00", "12:00"), w(4, "09:00", "12:00")])) == 2


def test_rejects_non_list_and_non_window_entries():
    with pytest.raises(ValueError, match="must be a list"):
        validate_weekly_availability(())
    with pytest.raises(ValueError, match="every window"):
        validate_weekly_availability(["09:00-10:00"])
