from datetime import datetime, timezone, timedelta

import pytest

from staff_roster import Shift
from roster_validation import validate_shift_conflicts


def shift(identifier, staff="worker-1", venue="venue-a", start=9, end=17, day=1, tz=timezone.utc):
    return Shift(
        identifier, staff, venue, "server", "floor",
        datetime(2026, 12, day, start, tzinfo=tz),
        datetime(2026, 12, day, end, tzinfo=tz),
    )


def test_adjacent_shifts_are_allowed():
    validate_shift_conflicts([shift("a", start=9, end=13), shift("b", start=13, end=17)])


def test_overlapping_shifts_for_same_staff_are_rejected():
    with pytest.raises(ValueError, match="overlapping shifts"):
        validate_shift_conflicts([shift("a", start=9, end=14), shift("b", start=13, end=17)])


def test_different_staff_can_work_concurrently():
    validate_shift_conflicts([shift("a", start=9, end=17), shift("b", staff="worker-2", start=9, end=17)])


def test_same_staff_in_different_venues_is_not_cross_compared():
    validate_shift_conflicts([shift("a", venue="venue-a"), shift("b", venue="venue-b")])


def test_cross_midnight_overlap_is_rejected():
    a = Shift("a", "worker-1", "venue-a", "server", "bar",
              datetime(2026, 12, 1, 22, tzinfo=timezone.utc),
              datetime(2026, 12, 2, 6, tzinfo=timezone.utc))
    b = Shift("b", "worker-1", "venue-a", "server", "floor",
              datetime(2026, 12, 2, 5, tzinfo=timezone.utc),
              datetime(2026, 12, 2, 10, tzinfo=timezone.utc))
    with pytest.raises(ValueError, match="overlapping shifts"):
        validate_shift_conflicts([a, b])


def test_duplicate_ids_and_naive_times_are_rejected():
    with pytest.raises(ValueError, match="duplicate shift id"):
        validate_shift_conflicts([shift("same"), shift("same", start=18, end=20)])
    naive = Shift("naive", "worker-1", "venue-a", "server", "floor",
                  datetime(2026, 12, 1, 9), datetime(2026, 12, 1, 10))
    with pytest.raises(ValueError, match="timezone-aware"):
        validate_shift_conflicts([naive])


def test_invalid_end_and_missing_identity_are_rejected():
    with pytest.raises(ValueError, match="end must be after start"):
        validate_shift_conflicts([shift("bad", start=10, end=10)])
    with pytest.raises(ValueError, match="identifiers are required"):
        validate_shift_conflicts([shift("", staff="worker-1")])
