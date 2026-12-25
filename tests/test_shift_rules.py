from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.shift_rules import ShiftWindow, find_staff_shift_conflict, validate_shift_window


def shift(start, end, *, venue="venue-a", staff="staff-1"):
    return ShiftWindow(venue, staff, start, end)


def test_overlapping_shift_for_same_venue_staff_is_detected():
    existing = shift(datetime(2026, 12, 25, 9, tzinfo=timezone.utc),
                     datetime(2026, 12, 25, 17, tzinfo=timezone.utc))
    candidate = shift(datetime(2026, 12, 25, 16, tzinfo=timezone.utc),
                      datetime(2026, 12, 25, 22, tzinfo=timezone.utc))
    assert find_staff_shift_conflict(candidate, [existing]) == existing


def test_adjacent_shifts_are_allowed_half_open_intervals():
    existing = shift(datetime(2026, 12, 25, 9, tzinfo=timezone.utc),
                     datetime(2026, 12, 25, 17, tzinfo=timezone.utc))
    candidate = shift(datetime(2026, 12, 25, 17, tzinfo=timezone.utc),
                      datetime(2026, 12, 25, 22, tzinfo=timezone.utc))
    assert find_staff_shift_conflict(candidate, [existing]) is None


def test_cross_midnight_overlap_is_detected():
    existing = shift(datetime(2026, 12, 25, 22, tzinfo=timezone.utc),
                     datetime(2026, 12, 26, 6, tzinfo=timezone.utc))
    candidate = shift(datetime(2026, 12, 26, 5, tzinfo=timezone.utc),
                      datetime(2026, 12, 26, 9, tzinfo=timezone.utc))
    assert find_staff_shift_conflict(candidate, [existing]) == existing


def test_offsets_are_compared_as_instants_not_wall_clock_values():
    existing = shift(datetime(2026, 12, 25, 10, tzinfo=timezone(timedelta(hours=1))),
                     datetime(2026, 12, 25, 18, tzinfo=timezone(timedelta(hours=1))))
    candidate = shift(datetime(2026, 12, 25, 16, tzinfo=timezone.utc),
                      datetime(2026, 12, 25, 20, tzinfo=timezone.utc))
    assert find_staff_shift_conflict(candidate, [existing]) == existing


def test_other_staff_or_venue_does_not_conflict():
    candidate = shift(datetime(2026, 12, 25, 10, tzinfo=timezone.utc),
                      datetime(2026, 12, 25, 18, tzinfo=timezone.utc))
    other_venue = shift(candidate.starts_at, candidate.ends_at, venue="venue-b")
    other_staff = shift(candidate.starts_at, candidate.ends_at, staff="staff-2")
    assert find_staff_shift_conflict(candidate, [other_venue, other_staff]) is None


@pytest.mark.parametrize("start,end", [
    (datetime(2026, 12, 25, 9), datetime(2026, 12, 25, 17, tzinfo=timezone.utc)),
    (datetime(2026, 12, 25, 9, tzinfo=timezone.utc), datetime(2026, 12, 25, 17)),
    (datetime(2026, 12, 25, 17, tzinfo=timezone.utc), datetime(2026, 12, 25, 9, tzinfo=timezone.utc)),
])
def test_naive_or_non_positive_windows_are_rejected(start, end):
    with pytest.raises(ValueError):
        validate_shift_window(shift(start, end))


def test_missing_scope_is_rejected():
    now = datetime(2026, 12, 25, 9, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="venue_id"):
        validate_shift_window(shift(now, now + timedelta(hours=1), venue=" "))
