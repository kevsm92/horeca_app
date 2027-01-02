"""Bounded, venue-scoped pagination for append-only membership history.

The caller must authorize the principal and resolve business/venue/membership
scope from trusted server state before invoking this read primitive.
"""
from __future__ import annotations

from staff_membership_store import MembershipStore


DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 100


def list_membership_event_page(
    store: MembershipStore,
    *,
    business_id: str,
    venue_id: str,
    membership_id: str,
    after_revision: int = 0,
    limit: int = DEFAULT_PAGE_SIZE,
) -> dict:
    """Return one bounded keyset page; revisions are unique per membership."""
    for name, value in (
        ("business_id", business_id),
        ("venue_id", venue_id),
        ("membership_id", membership_id),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} required")
    if isinstance(after_revision, bool) or not isinstance(after_revision, int) or after_revision < 0:
        raise ValueError("after_revision must be a non-negative integer")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_PAGE_SIZE:
        raise ValueError(f"limit must be between 1 and {MAX_PAGE_SIZE}")

    with store.connect() as conn:
        rows = conn.execute(
            """SELECT event_id,membership_id,business_id,venue_id,from_state,
                      to_state,revision,actor_id,occurred_at,reason_category
               FROM staff_membership_events
               WHERE business_id=? AND venue_id=? AND membership_id=?
                 AND revision>?
               ORDER BY revision ASC
               LIMIT ?""",
            (business_id, venue_id, membership_id, after_revision, limit + 1),
        ).fetchall()

    has_more = len(rows) > limit
    page = [dict(row) for row in rows[:limit]]
    return {
        "events": page,
        "next_after_revision": page[-1]["revision"] if has_more and page else None,
        "has_more": has_more,
    }
