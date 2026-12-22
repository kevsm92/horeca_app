from datetime import datetime, timedelta, timezone
import pytest

from horeca_ops.shift_rules import Shift, conflicting_shift_ids, validate_shift

UTC = timezone.utc
START = datetime(2026, 12, 22, 10, tzinfo=UTC)


def shift(id, venue="venue-a", employee="worker-a", start=START, end=None):
    return Shift(id, venue, employee, start, end or start + timedelta(hours=8))


def test_detects_same_employee_overlap_and_returns_stable_ids():
    candidate = shift("new")
    existing = [
        shift("z-overlap", start=START + timedelta(hours=7), end=START + timedelta(hours=9)),
        shift("a-overlap", start=START + timedelta(hours=2), end=START + timedelta(hours=3)),
        shift("adjacent", start=START - timedelta(hours=2), end=START),
    ]
    assert conflicting_shift_ids(candidate, existing) == ("a-overlap", "z-overlap")


def test_ignores_other_venue_and_other_employee():
    candidate = shift("new")
    existing = [
        shift("other-venue", venue="venue-b"),
        shift("other-worker", employee="worker-b"),
    ]
    assert conflicting_shift_ids(candidate, existing) == ()


def test_treats_endpoints_as_half_open():
    candidate = shift("new", end=START + timedelta(hours=8))
    adjacent = shift("next", start=START + timedelta(hours=8), end=START + timedelta(hours=12))
    assert conflicting_shift_ids(candidate, [adjacent]) == ()


def test_excludes_candidate_revision_from_its_own_conflicts():
    candidate = shift("same")
    assert conflicting_shift_ids(candidate, [candidate]) == ()


def test_compares_aware_datetimes_by_instant_across_offsets():
    plus_one = timezone(timedelta(hours=1))
    candidate = shift(
        "new",
        start=datetime(2026, 12, 22, 11, tzinfo=plus_one),
        end=datetime(2026, 12, 22, 13, tzinfo=plus_one),
    )
    existing = shift("utc", start=START, end=START + timedelta(hours=1))
    assert conflicting_shift_ids(candidate, [existing]) == ("utc",)


@pytest.mark.parametrize("field", ["starts_at", "ends_at"])
def test_rejects_naive_datetimes(field):
    values = dict(id="x", venue_id="v", employee_id="e",
                  starts_at=START, ends_at=START + timedelta(hours=1))
    values[field] = datetime(2026, 12, 22, 10)
    with pytest.raises(ValueError, match=f"{field} must be timezone-aware"):
        validate_shift(Shift(**values))


def test_rejects_non_positive_duration():
    with pytest.raises(ValueError, match="ends_at must be later"):
        validate_shift(shift("bad", end=START))


def test_rejects_blank_identity():
    with pytest.raises(ValueError, match="employee_id must be a non-empty string"):
        validate_shift(shift("bad", employee="  "))
