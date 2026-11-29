"""Offline, synthetic-data roster conflict guard; no HTTP or attendance inference.

Integration requires authenticated manager authorization and server-derived venue scope.
"""
from datetime import datetime, timezone
from dataclasses import dataclass


@dataclass(frozen=True)
class Shift:
    id: str
    venue_id: str
    staff_id: str
    station_id: str
    starts_at: datetime
    ends_at: datetime


def validate_shift(candidate: Shift, existing: tuple[Shift, ...]) -> None:
    """Reject invalid times and overlapping shifts for the same worker, even across venues."""
    if not all((candidate.id, candidate.venue_id, candidate.staff_id, candidate.station_id)):
        raise ValueError('shift identity, venue, staff and station are required')
    if candidate.starts_at.tzinfo is None or candidate.ends_at.tzinfo is None:
        raise ValueError('shift times must be timezone-aware')
    start = candidate.starts_at.astimezone(timezone.utc)
    end = candidate.ends_at.astimezone(timezone.utc)
    if start >= end:
        raise ValueError('shift end must follow start')
    for prior in existing:
        if prior.id == candidate.id:
            raise ValueError('duplicate shift id')
        if prior.staff_id != candidate.staff_id:
            continue
        if prior.starts_at.tzinfo is None or prior.ends_at.tzinfo is None:
            raise ValueError('existing shift has naive timestamps')
        if start < prior.ends_at.astimezone(timezone.utc) and prior.starts_at.astimezone(timezone.utc) < end:
            raise ValueError('overlapping worker shifts')


if __name__ == '__main__':
    import unittest
    from datetime import timedelta
    from zoneinfo import ZoneInfo

    class ShiftValidationTests(unittest.TestCase):
        def setUp(self):
            self.t = datetime(2026, 11, 30, 22, 0, tzinfo=ZoneInfo('Europe/Brussels'))
            self.shift = Shift('a', 'venue-1', 'fictional-worker', 'bar', self.t, self.t + timedelta(hours=4))

        def test_valid_cross_midnight(self):
            validate_shift(self.shift, ())

        def test_overlap_same_worker_even_different_venue(self):
            other = Shift('b', 'venue-2', 'fictional-worker', 'kitchen', self.t + timedelta(hours=1), self.t + timedelta(hours=5))
            with self.assertRaisesRegex(ValueError, 'overlapping'):
                validate_shift(other, (self.shift,))

        def test_adjacent_allowed(self):
            other = Shift('b', 'venue-1', 'fictional-worker', 'bar', self.t + timedelta(hours=4), self.t + timedelta(hours=6))
            validate_shift(other, (self.shift,))

        def test_different_worker_allowed(self):
            other = Shift('b', 'venue-1', 'another-fictional-worker', 'bar', self.t, self.t + timedelta(hours=2))
            validate_shift(other, (self.shift,))

        def test_naive_rejected(self):
            other = Shift('b', 'venue-1', 'fictional-worker', 'bar', self.t.replace(tzinfo=None), self.t)
            with self.assertRaisesRegex(ValueError, 'timezone-aware'):
                validate_shift(other, ())

        def test_inverted_rejected(self):
            other = Shift('b', 'venue-1', 'fictional-worker', 'bar', self.t, self.t)
            with self.assertRaisesRegex(ValueError, 'follow'):
                validate_shift(other, ())

        def test_duplicate_id_rejected(self):
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                validate_shift(self.shift, (self.shift,))

    unittest.main(verbosity=2)
