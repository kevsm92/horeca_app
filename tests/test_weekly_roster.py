from datetime import datetime, timedelta, timezone
import pytest
from horeca_ops.weekly_roster import ShiftRecord, project_weekly_roster

UTC = timezone.utc
START = datetime(2026, 12, 28, 0, tzinfo=UTC)
END = START + timedelta(days=7)

def shift(**overrides):
    values = dict(shift_id="shift-1", venue_id="venue-a", staff_id="staff-1", staff_label="Alex Demo", role="Server", station_id="floor", starts_at=START + timedelta(hours=9), ends_at=START + timedelta(hours=17))
    values.update(overrides)
    return ShiftRecord(**values)

def test_week_window_is_half_open_and_includes_cross_midnight_overlap():
    result = project_weekly_roster(records=[shift(starts_at=END-timedelta(hours=2), ends_at=END+timedelta(hours=4))], server_venue_id="venue-a", window_start=START, window_end=END)
    assert len(result) == 1 and result[0].ends_at == END+timedelta(hours=4)

def test_shift_starting_at_window_end_is_excluded():
    assert project_weekly_roster(records=[shift(starts_at=END, ends_at=END+timedelta(hours=2))], server_venue_id="venue-a", window_start=START, window_end=END) == ()

def test_foreign_venue_is_excluded_and_schedule_never_implies_presence():
    result = project_weekly_roster(records=[shift(), shift(shift_id="foreign", venue_id="venue-b")], server_venue_id="venue-a", window_start=START, window_end=END)
    assert len(result) == 1 and result[0].attendance == "not-clocked-in"

def test_only_explicit_open_punch_is_clocked_in_and_closed_punch_is_clocked_out():
    records = [shift(shift_id="open", clocked_in_at=START+timedelta(hours=9)), shift(shift_id="closed", clocked_in_at=START+timedelta(hours=9), clocked_out_at=START+timedelta(hours=16))]
    result = project_weekly_roster(records=records, server_venue_id="venue-a", window_start=START, window_end=END)
    assert {r.shift_id: r.attendance for r in result} == {"open": "clocked-in", "closed": "clocked-out"}

def test_results_are_sorted_by_start_then_staff_and_shift():
    records = [shift(shift_id="b", staff_id="b"), shift(shift_id="a", staff_id="a")]
    result = project_weekly_roster(records=records, server_venue_id="venue-a", window_start=START, window_end=END)
    assert [r.shift_id for r in result] == ["a", "b"]

@pytest.mark.parametrize("start,end", [(datetime(2026,12,28), END), (START, datetime(2027,1,4))])
def test_naive_window_timestamps_are_rejected(start, end):
    with pytest.raises(ValueError, match="timezone-aware"):
        project_weekly_roster(records=[], server_venue_id="venue-a", window_start=start, window_end=end)

def test_invalid_window_and_duplicate_ids_are_rejected():
    with pytest.raises(ValueError, match="window_end must be after"):
        project_weekly_roster(records=[], server_venue_id="venue-a", window_start=END, window_end=START)
    with pytest.raises(ValueError, match="duplicate shift_id"):
        project_weekly_roster(records=[shift(), shift(staff_id="staff-2")], server_venue_id="venue-a", window_start=START, window_end=END)

def test_clock_out_requires_clock_in_and_invalid_interval_is_rejected():
    with pytest.raises(ValueError, match="clock-out requires"):
        project_weekly_roster(records=[shift(clocked_out_at=START+timedelta(hours=16))], server_venue_id="venue-a", window_start=START, window_end=END)
    with pytest.raises(ValueError, match="shift end must be after"):
        project_weekly_roster(records=[shift(ends_at=START+timedelta(hours=9))], server_venue_id="venue-a", window_start=START, window_end=END)
