"""Offline scheduled station-coverage gaps; never evidence of attendance."""
from datetime import datetime, timezone


def scheduled_coverage_gaps(shifts, venue_id, station_id, window_start, window_end):
    """Return uncovered UTC half-open intervals within an aware query window."""
    def utc(value):
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
            raise ValueError('aware datetime required')
        return value.astimezone(timezone.utc)
    start, end = utc(window_start), utc(window_end)
    if end <= start:
        raise ValueError('invalid window')
    intervals = []
    for shift in shifts:
        if shift['venue_id'] != venue_id or shift['station_id'] != station_id:
            continue
        a, b = utc(shift['start_utc']), utc(shift['end_utc'])
        if b <= a:
            raise ValueError('invalid shift')
        if a < end and b > start:
            intervals.append((max(a, start), min(b, end)))
    cursor, gaps = start, []
    for a, b in sorted(intervals):
        if a > cursor:
            gaps.append((cursor, a))
        cursor = max(cursor, b)
    if cursor < end:
        gaps.append((cursor, end))
    return gaps


if __name__ == '__main__':
    import unittest
    from datetime import timedelta

    class Tests(unittest.TestCase):
        def setUp(self):
            self.a = datetime(2026, 11, 29, 20, tzinfo=timezone.utc)
            self.b = self.a + timedelta(hours=4)
            self.shift = dict(venue_id='fictional-a', station_id='bar', start_utc=self.a,
                              end_utc=self.a + timedelta(hours=2))

        def test_gap_after_shift(self):
            self.assertEqual(scheduled_coverage_gaps([self.shift], 'fictional-a', 'bar', self.a, self.b),
                             [(self.a + timedelta(hours=2), self.b)])

        def test_other_venue_not_counted(self):
            self.assertEqual(scheduled_coverage_gaps([self.shift], 'fictional-b', 'bar', self.a, self.b),
                             [(self.a, self.b)])

        def test_adjacent_shifts_cover_window(self):
            other = {**self.shift, 'start_utc': self.a + timedelta(hours=2), 'end_utc': self.b}
            self.assertEqual(scheduled_coverage_gaps([self.shift, other], 'fictional-a', 'bar', self.a, self.b), [])

        def test_naive_window_rejected(self):
            with self.assertRaises(ValueError):
                scheduled_coverage_gaps([], 'fictional-a', 'bar', self.a.replace(tzinfo=None), self.b)

    unittest.main()
