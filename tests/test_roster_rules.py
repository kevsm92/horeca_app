from datetime import datetime, timedelta, timezone
import pytest
from horeca_ops.roster_rules import find_staff_shift_overlaps

UTC = timezone.utc


def shift(id, staff, start, end):
    return {"id": id, "staff_id": staff, "start_at": start, "end_at": end}


def test_overlapping_shifts_for_same_staff_are_reported():
    a = shift("a", "staff-1", datetime(2026, 12, 23, 9, tzinfo=UTC), datetime(2026, 12, 23, 17, tzinfo=UTC))
    b = shift("b", "staff-1", datetime(2026, 12, 23, 16, tzinfo=UTC), datetime(2026, 12, 23, 22, tzinfo=UTC))
    assert find_staff_shift_overlaps([a, b]) == (("a", "b"),)


def test_different_staff_and_adjacent_shifts_are_allowed():
    start = datetime(2026, 12, 23, 9, tzinfo=UTC)
    middle = start + timedelta(hours=4)
    end = middle + timedelta(hours=4)
    assert find_staff_shift_overlaps([
        shift("a", "s1", start, middle),
        shift("b", "s1", middle, end),
        shift("c", "s2", start, end),
    ]) == ()


def test_cross_midnight_overlap_is_detected():
    start = datetime(2026, 12, 23, 22, tzinfo=UTC)
    midnight = datetime(2026, 12, 24, 0, tzinfo=UTC)
    end = datetime(2026, 12, 24, 2, tzinfo=UTC)
    assert find_staff_shift_overlaps([
        shift("night", "s1", start, end),
        shift("early", "s1", midnight, end),
    ]) == (("early", "night"),)


@pytest.mark.parametrize("items", [
    [shift("x", "s", datetime(2026, 1, 1, 9), datetime(2026, 1, 1, 10, tzinfo=UTC))],
    [shift("x", "s", datetime(2026, 1, 1, 10, tzinfo=UTC), datetime(2026, 1, 1, 10, tzinfo=UTC))],
    [shift("x", "s", datetime(2026, 1, 1, 11, tzinfo=UTC), datetime(2026, 1, 1, 10, tzinfo=UTC))],
    [
        shift("x", "s", datetime(2026, 1, 1, 9, tzinfo=UTC), datetime(2026, 1, 1, 10, tzinfo=UTC)),
        shift("x", "s", datetime(2026, 1, 1, 11, tzinfo=UTC), datetime(2026, 1, 1, 12, tzinfo=UTC)),
    ],
])
def test_invalid_shift_bounds_or_duplicate_ids_fail_closed(items):
    with pytest.raises(ValueError):
        find_staff_shift_overlaps(items)
