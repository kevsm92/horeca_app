from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import pytest

from horeca_ops.attendance import AttendanceEvent
from horeca_ops.attendance_summary import summarize_attendance

UTC = timezone.utc
BASE = datetime(2026, 12, 28, 8, 0, tzinfo=UTC)


def event(event_id, kind, minutes, employee="staff-demo"):
    return AttendanceEvent(event_id, "venue-demo", employee, kind, BASE + timedelta(minutes=minutes))


def test_closed_shift_sums_work_and_breaks_across_multiple_intervals():
    events = [event("1", "CLOCK_IN", 0), event("2", "BREAK_START", 120), event("3", "BREAK_END", 150), event("4", "CLOCK_OUT", 300)]
    result = summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=events, as_of=BASE + timedelta(hours=6))
    assert (result.worked_seconds, result.break_seconds) == (270 * 60, 30 * 60)
    assert result.status == "CLOCKED_OUT" and not result.session_open


def test_open_working_interval_is_estimated_only_to_as_of():
    result = summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=[event("1", "CLOCK_IN", 0)], as_of=BASE + timedelta(minutes=75))
    assert result.worked_seconds == 75 * 60 and result.break_seconds == 0
    assert result.status == "WORKING" and result.session_open


def test_open_break_is_separate_from_worked_time():
    events = [event("1", "CLOCK_IN", 0), event("2", "BREAK_START", 60)]
    result = summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=events, as_of=BASE + timedelta(minutes=90))
    assert result.worked_seconds == 60 * 60 and result.break_seconds == 30 * 60
    assert result.status == "ON_BREAK" and result.session_open


def test_cross_midnight_intervals_use_elapsed_aware_time():
    start = datetime(2026, 12, 28, 23, 30, tzinfo=UTC)
    events = [AttendanceEvent("1", "venue-demo", "staff-demo", "CLOCK_IN", start), AttendanceEvent("2", "venue-demo", "staff-demo", "CLOCK_OUT", start + timedelta(hours=2))]
    result = summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=events, as_of=start + timedelta(hours=3))
    assert result.worked_seconds == 7200


def test_dst_spring_forward_uses_elapsed_time_not_wall_clock_time():
    brussels = ZoneInfo("Europe/Brussels")
    start = datetime(2027, 3, 28, 1, 30, tzinfo=brussels)
    end = datetime(2027, 3, 28, 4, 30, tzinfo=brussels)
    events = [
        AttendanceEvent("1", "venue-demo", "staff-demo", "CLOCK_IN", start),
        AttendanceEvent("2", "venue-demo", "staff-demo", "CLOCK_OUT", end),
    ]
    result = summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=events, as_of=end + timedelta(hours=1))
    assert result.worked_seconds == 2 * 60 * 60


def test_other_employees_are_not_included_and_empty_history_is_zero():
    result = summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=[event("1", "CLOCK_IN", 0, "other")], as_of=BASE)
    assert result.worked_seconds == result.break_seconds == 0
    assert result.status == "CLOCKED_OUT"


def test_rejects_as_of_before_last_event_and_naive_as_of():
    events = [event("1", "CLOCK_IN", 10)]
    with pytest.raises(ValueError, match="must not precede"):
        summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=events, as_of=BASE)
    with pytest.raises(ValueError, match="timezone-aware"):
        summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=events, as_of=datetime(2026, 12, 28, 9))


def test_invalid_transition_and_cross_venue_events_fail_closed():
    with pytest.raises(ValueError, match="invalid transition"):
        summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=[event("1", "BREAK_START", 0)], as_of=BASE + timedelta(minutes=1))
    bad = AttendanceEvent("1", "venue-other", "staff-demo", "CLOCK_IN", BASE)
    with pytest.raises(ValueError, match="cross-venue"):
        summarize_attendance(venue_id="venue-demo", employee_id="staff-demo", events=[bad], as_of=BASE + timedelta(minutes=1))
