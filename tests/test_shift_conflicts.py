from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.shift_conflicts import ShiftConflict, ShiftInterval, find_shift_conflicts


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def shift(shift_id, *, staff="staff-1", venue="venue-a", start=0, end=2, **overrides):
    values = dict(
        shift_id=shift_id,
        staff_id=staff,
        venue_id=venue,
        starts_at=NOW + timedelta(hours=start),
        ends_at=NOW + timedelta(hours=end),
    )
    values.update(overrides)
    return ShiftInterval(**values)


def detect(*records, venue="venue-a"):
    return find_shift_conflicts(shifts=records, server_venue_id=venue)


def test_overlapping_shifts_for_same_staff_are_reported_deterministically():
    assert detect(shift("b", start=1, end=3), shift("a")) == (
        ShiftConflict("staff-1", "a", "b"),
    )


def test_adjacent_half_open_intervals_do_not_conflict():
    assert detect(shift("a", start=0, end=2), shift("b", start=2, end=4)) == ()


def test_different_staff_members_may_work_overlapping_shifts():
    assert detect(shift("a"), shift("b", staff="staff-2", start=1)) == ()


def test_foreign_venue_shifts_are_excluded():
    assert detect(shift("a"), shift("foreign", venue="venue-b", start=1)) == ()


def test_cross_midnight_overlap_is_detected():
    assert detect(shift("late", start=22, end=26), shift("early", start=24, end=28))


def test_multiple_overlaps_are_all_returned():
    result = detect(
        shift("a", start=0, end=3),
        shift("b", start=1, end=4),
        shift("c", start=2, end=5),
    )
    assert result == (
        ShiftConflict("staff-1", "a", "b"),
        ShiftConflict("staff-1", "a", "c"),
        ShiftConflict("staff-1", "b", "c"),
    )


def test_duplicate_shift_ids_within_venue_are_rejected():
    with pytest.raises(ValueError, match="unique within the venue"):
        detect(shift("same"), shift("same", start=3))


def test_invalid_or_naive_interval_is_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        detect(shift("naive", starts_at=datetime(2026, 12, 30, 12)))
    with pytest.raises(ValueError, match="shift end must be after shift start"):
        detect(shift("invalid", start=2, end=2))


def test_empty_server_venue_is_rejected():
    with pytest.raises(ValueError, match="server_venue_id must be a non-empty string"):
        detect(shift("a"), venue=" ")


def test_invalid_foreign_venue_payload_is_not_inspected():
    foreign = ShiftInterval("foreign", " ", "venue-b", datetime(2026, 1, 1), datetime(2026, 1, 2))
    assert detect(shift("local"), foreign) == ()
