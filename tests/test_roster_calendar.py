from datetime import date, datetime
import pytest

from horeca_ops.roster_calendar import week_dates, week_window


def test_week_window_for_current_saturday_is_monday_through_sunday():
    assert week_window(date(2026, 12, 26)) == (
        date(2026, 12, 21),
        date(2026, 12, 27),
    )


def test_week_window_crosses_year_boundary():
    assert week_window(date(2027, 1, 1)) == (
        date(2026, 12, 28),
        date(2027, 1, 3),
    )


def test_monday_anchor_stays_in_same_week():
    assert week_window(date(2026, 12, 21)) == (
        date(2026, 12, 21),
        date(2026, 12, 27),
    )


def test_week_dates_contains_exactly_seven_ordered_days():
    days = week_dates(date(2026, 12, 26))
    assert len(days) == 7
    assert days[0] == date(2026, 12, 21)
    assert days[-1] == date(2026, 12, 27)
    assert all((right - left).days == 1 for left, right in zip(days, days[1:]))


def test_datetime_is_rejected_to_prevent_implicit_timezone_assumptions():
    with pytest.raises(TypeError, match="anchor must be a date, not a datetime"):
        week_window(datetime(2026, 12, 26, 12))
