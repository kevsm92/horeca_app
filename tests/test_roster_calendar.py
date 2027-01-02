from datetime import date, datetime, timezone
import pytest

from horeca_ops.roster_calendar import venue_week_window, week_dates, week_window


def test_week_window_for_current_saturday_is_monday_through_sunday():
    assert week_window(date(2026, 12, 26)) == (date(2026, 12, 21), date(2026, 12, 27))


def test_week_window_crosses_year_boundary():
    assert week_window(date(2027, 1, 1)) == (date(2026, 12, 28), date(2027, 1, 3))


def test_monday_anchor_stays_in_same_week():
    assert week_window(date(2026, 12, 21)) == (date(2026, 12, 21), date(2026, 12, 27))


def test_week_dates_contains_exactly_seven_ordered_days():
    days = week_dates(date(2026, 12, 26))
    assert len(days) == 7
    assert days[0] == date(2026, 12, 21)
    assert days[-1] == date(2026, 12, 27)
    assert all((right - left).days == 1 for left, right in zip(days, days[1:]))


def test_datetime_is_rejected_by_date_only_helper():
    with pytest.raises(TypeError, match="anchor must be a date, not a datetime"):
        week_window(datetime(2026, 12, 26, 12))


def test_venue_timezone_controls_week_when_utc_date_is_different():
    instant = datetime(2026, 12, 20, 23, 30, tzinfo=timezone.utc)
    assert venue_week_window(instant, "Europe/Brussels") == (date(2026, 12, 21), date(2026, 12, 27))


def test_venue_week_window_handles_dst_offset_using_zoneinfo():
    instant = datetime(2027, 3, 28, 0, 30, tzinfo=timezone.utc)
    assert venue_week_window(instant, "Europe/Brussels") == (date(2027, 3, 22), date(2027, 3, 28))


@pytest.mark.parametrize("instant", [datetime(2026, 12, 26, 12), date(2026, 12, 26)])
def test_venue_week_window_rejects_naive_or_non_datetime_input(instant):
    with pytest.raises(ValueError, match="instant must be timezone-aware"):
        venue_week_window(instant, "Europe/Brussels")


@pytest.mark.parametrize("zone", ["", "Mars/Olympus", None])
def test_venue_week_window_rejects_invalid_timezone(zone):
    with pytest.raises(ValueError, match="venue_timezone"):
        venue_week_window(datetime(2026, 12, 26, tzinfo=timezone.utc), zone)
