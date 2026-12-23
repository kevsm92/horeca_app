from datetime import datetime, timezone
import pytest
from horeca_ops.roster_revision import RosterRevision, publish_revision

NOW = datetime(2026, 12, 23, 8, tzinfo=timezone.utc)
BASE = RosterRevision("venue-demo", "2026-12-21", 4)


def publish(**kw):
    args = dict(venue_id="venue-demo", week_start="2026-12-21", expected_revision=4, published_at=NOW)
    args.update(kw)
    return publish_revision(BASE, **args)


def test_publish_advances_exactly_one_revision():
    result = publish()
    assert (result.venue_id, result.week_start, result.revision, result.published_at) == ("venue-demo", "2026-12-21", 5, NOW)


def test_stale_revision_is_rejected():
    with pytest.raises(RuntimeError, match="revision conflict"):
        publish(expected_revision=3)


def test_cross_venue_and_week_scope_are_rejected():
    with pytest.raises(PermissionError):
        publish(venue_id="venue-other")
    with pytest.raises(PermissionError):
        publish(week_start="2026-12-28")


def test_naive_timestamp_is_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        publish(published_at=datetime(2026, 12, 23, 8))


def test_timestamp_cannot_move_backwards():
    current = RosterRevision("venue-demo", "2026-12-21", 4, NOW)
    with pytest.raises(ValueError, match="move backwards"):
        publish_revision(current, venue_id="venue-demo", week_start="2026-12-21", expected_revision=4,
                         published_at=datetime(2026, 12, 22, tzinfo=timezone.utc))


@pytest.mark.parametrize("revision", [-1, True, 4.5])
def test_invalid_expected_revision(revision):
    with pytest.raises(ValueError, match="non-negative integer"):
        publish(expected_revision=revision)
