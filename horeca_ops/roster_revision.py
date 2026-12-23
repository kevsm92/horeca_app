"""Pure policy helpers for optimistic-concurrency control of weekly rosters."""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class RosterRevision:
    venue_id: str
    week_start: str  # ISO date, Monday in the venue's calendar
    revision: int
    published_at: datetime | None = None


def publish_revision(current: RosterRevision, *, venue_id: str, week_start: str,
                     expected_revision: int, published_at: datetime) -> RosterRevision:
    """Return the next published revision, rejecting stale or cross-venue writes.

    This is a domain guard, not persistence or authorization. Callers must derive
    venue_id from the authenticated server-side principal and update atomically.
    """
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id must be non-empty")
    if current.venue_id != venue_id or current.week_start != week_start:
        raise PermissionError("roster scope mismatch")
    if not isinstance(expected_revision, int) or isinstance(expected_revision, bool) or expected_revision < 0:
        raise ValueError("expected_revision must be a non-negative integer")
    if current.revision != expected_revision:
        raise RuntimeError("roster revision conflict")
    if published_at.tzinfo is None or published_at.utcoffset() is None:
        raise ValueError("published_at must be timezone-aware")
    if current.published_at is not None and published_at < current.published_at:
        raise ValueError("published_at must not move backwards")
    return RosterRevision(current.venue_id, current.week_start, current.revision + 1, published_at)
