"""Offline roster revision guard; NOT an authorization or persistence boundary."""
from dataclasses import dataclass
from datetime import datetime

class RosterConflict(ValueError):
    """Stale revision or overlapping shift; no write should occur."""

@dataclass(frozen=True)
class Shift:
    staff_id: str
    starts_at: datetime
    ends_at: datetime

def validate_roster_edit(existing: tuple[Shift, ...], proposed: Shift,
                         *, expected_revision: int, actual_revision: int) -> None:
    """Preflight validation; storage must recheck revision atomically in transaction."""
    if not isinstance(expected_revision, int) or isinstance(expected_revision, bool) or expected_revision < 0:
        raise ValueError('invalid expected revision')
    if expected_revision != actual_revision:
        raise RosterConflict('stale roster revision')
    if not proposed.staff_id.strip():
        raise ValueError('staff ID required')
    for shift in (*existing, proposed):
        if shift.starts_at.tzinfo is None or shift.starts_at.utcoffset() is None or shift.ends_at.tzinfo is None or shift.ends_at.utcoffset() is None:
            raise ValueError('timezone-aware shift timestamps required')
        if shift.starts_at >= shift.ends_at:
            raise ValueError('shift end must follow start')
    for shift in existing:
        if shift.staff_id == proposed.staff_id and shift.starts_at < proposed.ends_at and proposed.starts_at < shift.ends_at:
            raise RosterConflict('overlapping staff shift')
