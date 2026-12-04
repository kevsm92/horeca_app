"""Offline synthetic roster overlap rules; not attendance or publishing."""

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Shift:
    venue_id: str
    worker_id: str
    start: datetime
    end: datetime


def validate_shift(shift: Shift) -> None:
    if not shift.venue_id or not shift.worker_id:
        raise ValueError("venue and worker are required")
    for instant in (shift.start, shift.end):
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("timezone-aware timestamps required")
    if shift.start >= shift.end:
        raise ValueError("shift end must follow start")


def conflicts(candidate: Shift, existing: list[Shift]) -> bool:
    """Same-worker, same-venue half-open interval overlap, including overnight."""
    validate_shift(candidate)
    for shift in existing:
        validate_shift(shift)
        if shift.venue_id != candidate.venue_id or shift.worker_id != candidate.worker_id:
            continue
        if candidate.start < shift.end and shift.start < candidate.end:
            return True
    return False


if __name__ == "__main__":
    import unittest
    from datetime import timedelta

    class RosterWeekRulesTests(unittest.TestCase):
        def setUp(self):
            self.t = datetime(2026, 11, 29, 22, tzinfo=timezone.utc)
            self.base = Shift("fictional-venue-a", "fictional-worker-a", self.t, self.t + timedelta(hours=8))

        def test_overlap_rejected_across_midnight(self):
            self.assertTrue(conflicts(Shift("fictional-venue-a", "fictional-worker-a", self.t + timedelta(hours=7), self.t + timedelta(hours=9)), [self.base]))

        def test_adjacent_allowed(self):
            self.assertFalse(conflicts(Shift("fictional-venue-a", "fictional-worker-a", self.t + timedelta(hours=8), self.t + timedelta(hours=10)), [self.base]))

        def test_other_worker_or_venue_isolated(self):
            for venue, worker in [("fictional-venue-b", "fictional-worker-a"), ("fictional-venue-a", "fictional-worker-b")]:
                self.assertFalse(conflicts(Shift(venue, worker, self.t, self.t + timedelta(hours=8)), [self.base]))

        def test_naive_timestamp_rejected(self):
            with self.assertRaisesRegex(ValueError, "timezone-aware"):
                conflicts(Shift("fictional-venue-a", "fictional-worker-a", self.t.replace(tzinfo=None), self.t + timedelta(hours=1)), [])

        def test_invalid_range_rejected(self):
            with self.assertRaisesRegex(ValueError, "follow"):
                conflicts(Shift("fictional-venue-a", "fictional-worker-a", self.t, self.t), [])

    unittest.main(verbosity=2)
