"""Optimistic concurrency guard for venue-scoped weekly roster writes.

This pure domain helper does not persist data or authorize callers. The storage
adapter must execute the comparison and update atomically (SQL UPDATE ... WHERE
venue_id = ? AND revision = ?) and must derive venue/actor from trusted context.
"""
from __future__ import annotations


class RosterRevisionConflict(Exception):
    """Raised when a roster write is based on a stale revision."""

    def __init__(self, *, expected_revision: int, current_revision: int) -> None:
        self.expected_revision = expected_revision
        self.current_revision = current_revision
        super().__init__(
            f"roster revision conflict: expected {expected_revision}, current {current_revision}"
        )


def next_roster_revision(*, current_revision: int, expected_revision: int) -> int:
    """Return the next revision or fail closed when the caller's snapshot is stale.

    Revisions are non-negative integers (booleans are rejected despite being
    Python integers). A successful write advances exactly once; callers must
    persist this value with an atomic compare-and-swap in the same transaction
    as the roster mutation and its audit event.
    """
    for value, name in (
        (current_revision, "current_revision"),
        (expected_revision, "expected_revision"),
    ):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    if expected_revision != current_revision:
        raise RosterRevisionConflict(
            expected_revision=expected_revision,
            current_revision=current_revision,
        )
    return current_revision + 1
