from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from horeca_ops.shift_time import shift_duration_minutes


def test_overnight_shift_uses_next_calendar_day():
    start = datetime(2026, 12, 26, 22, 0, tzinfo=timezone.utc)
    end = datetime(2026, 12, 27, 6, 30, tzinfo=timezone.utc)
    assert shift_duration_minutes(start, end) == 510


def test_dst_spring_transition_returns_elapsed_not_wall_clock_minutes():
    brussels = ZoneInfo("Europe/Brussels")
    start = datetime(2027, 3, 28, 1, 30, tzinfo=brussels)
    end = datetime(2027, 3, 28, 3, 30, tzinfo=brussels)
    assert shift_duration_minutes(start, end) == 60


def test_dst_autumn_transition_returns_elapsed_not_wall_clock_minutes():
    brussels = ZoneInfo("Europe/Brussels")
    start = datetime(2027, 10, 31, 1, 30, tzinfo=brussels)
    end = datetime(2027, 10, 31, 3, 30, tzinfo=brussels)
    assert shift_duration_minutes(start, end) == 180


@pytest.mark.parametrize("start,end", [
    (datetime(2026, 12, 26, 9), datetime(2026, 12, 26, 10, tzinfo=timezone.utc)),
    (datetime(2026, 12, 26, 9, tzinfo=timezone.utc), datetime(2026, 12, 26, 10)),
])
def test_rejects_naive_endpoints(start, end):
    with pytest.raises(ValueError, match="timezone-aware"):
        shift_duration_minutes(start, end)


def test_rejects_non_positive_elapsed_interval():
    point = datetime(2026, 12, 26, 9, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="end must be later"):
        shift_duration_minutes(point, point)
    with pytest.raises(ValueError, match="end must be later"):
        shift_duration_minutes(point, point - timedelta(minutes=1))


def test_rejects_sub_minute_precision_instead_of_silently_rounding():
    start = datetime(2026, 12, 26, 9, 0, 1, tzinfo=timezone.utc)
    end = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="whole minute"):
        shift_duration_minutes(start, end)
