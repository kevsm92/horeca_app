from datetime import datetime, timezone, timedelta
import pytest

from staff_roster import Shift
from roster_rest_advisory import find_short_rest_gaps


def shift(id, staff, start, end, venue="v"):
    return Shift(id, staff, venue, "server", "floor", start, end)


def test_flags_gap_below_configured_threshold_without_blocking():
    a = shift("a", "s", datetime(2026, 12, 1, 8, tzinfo=timezone.utc), datetime(2026, 12, 1, 16, tzinfo=timezone.utc))
    b = shift("b", "s", datetime(2026, 12, 2, 1, tzinfo=timezone.utc), datetime(2026, 12, 2, 8, tzinfo=timezone.utc))
    result = find_short_rest_gaps([b, a], minimum_rest_minutes=600)
    assert len(result) == 1
    assert (result[0].earlier_shift_id, result[0].later_shift_id) == ("a", "b")
    assert result[0].actual_rest_minutes == 540


def test_exact_threshold_is_not_flagged_and_venue_scope_is_separate():
    start = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)
    a = shift("a", "s", start, start + timedelta(hours=8), "v1")
    b = shift("b", "s", start + timedelta(hours=18), start + timedelta(hours=24), "v1")
    c = shift("c", "s", start + timedelta(hours=9), start + timedelta(hours=12), "v2")
    assert find_short_rest_gaps([a, b, c], minimum_rest_minutes=600) == []


def test_offset_equivalent_instants_are_compared_in_utc():
    a = shift("a", "s", datetime(2026, 12, 1, 8, tzinfo=timezone.utc), datetime(2026, 12, 1, 16, tzinfo=timezone.utc))
    b = shift("b", "s", datetime(2026, 12, 1, 18, tzinfo=timezone(timedelta(hours=2))), datetime(2026, 12, 2, 2, tzinfo=timezone(timedelta(hours=2))))
    result = find_short_rest_gaps([a, b], minimum_rest_minutes=180)
    assert len(result) == 1 and result[0].actual_rest_minutes == 0


@pytest.mark.parametrize("value", [-1, True, 1.5, "600"])
def test_rejects_invalid_threshold(value):
    with pytest.raises(ValueError):
        find_short_rest_gaps([], minimum_rest_minutes=value)


def test_rejects_naive_timestamps():
    a = shift("a", "s", datetime(2026, 12, 1, 8), datetime(2026, 12, 1, 16))
    with pytest.raises(ValueError, match="timezone-aware"):
        find_short_rest_gaps([a], minimum_rest_minutes=600)
