"""Offline roster conflict guard; not an authenticated publishing endpoint."""
from datetime import datetime


def validate_shift(candidate, existing):
    """Validate timezone-aware half-open shift interval and staff overlap."""
    required = ("venue_id", "staff_id", "start", "end")
    if any(key not in candidate for key in required):
        raise ValueError("missing required shift field")
    start, end = candidate["start"], candidate["end"]
    if not isinstance(start, datetime) or not isinstance(end, datetime):
        raise ValueError("start/end must be datetimes")
    if start.tzinfo is None or end.tzinfo is None or start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("start/end must have timezone offsets")
    if end <= start:
        raise ValueError("shift end must be after start")
    if not candidate["venue_id"] or not candidate["staff_id"]:
        raise ValueError("venue_id and staff_id required")
    for shift in existing:
        if shift["venue_id"] != candidate["venue_id"] or shift["staff_id"] != candidate["staff_id"]:
            continue
        if candidate.get("id") is not None and shift.get("id") == candidate["id"]:
            continue
        other_start, other_end = shift["start"], shift["end"]
        if other_start.tzinfo is None or other_end.tzinfo is None or other_start.utcoffset() is None or other_end.utcoffset() is None:
            raise ValueError("existing shift lacks timezone")
        if start < other_end and other_start < end:
            raise ValueError("staff shift overlap")
    return True


if __name__ == "__main__":
    import unittest
    from datetime import timedelta, timezone

    UTC = timezone.utc

    def shift(venue, staff, hour, duration=2, **kwargs):
        start = datetime(2026, 11, 30, hour, tzinfo=UTC)
        return dict(venue_id=venue, staff_id=staff, start=start, end=start + timedelta(hours=duration), **kwargs)

    class Tests(unittest.TestCase):
        def test_overlap_rejected(self):
            with self.assertRaisesRegex(ValueError, "overlap"):
                validate_shift(shift("a", "x", 11), [shift("a", "x", 10)])

        def test_adjacent_allowed(self):
            self.assertTrue(validate_shift(shift("a", "x", 12), [shift("a", "x", 10)]))

        def test_venue_isolation(self):
            self.assertTrue(validate_shift(shift("b", "x", 11), [shift("a", "x", 10)]))

        def test_staff_isolation(self):
            self.assertTrue(validate_shift(shift("a", "y", 11), [shift("a", "x", 10)]))

        def test_self_edit(self):
            self.assertTrue(validate_shift(shift("a", "x", 11, id="s1"), [shift("a", "x", 10, id="s1")]))

        def test_naive_rejected(self):
            s = shift("a", "x", 10)
            s["start"] = s["start"].replace(tzinfo=None)
            with self.assertRaisesRegex(ValueError, "timezone"):
                validate_shift(s, [])

        def test_overnight_overlap(self):
            s = shift("a", "x", 23, 4)
            next_day = dict(s, start=s["start"] + timedelta(hours=2), end=s["end"] + timedelta(hours=2))
            with self.assertRaisesRegex(ValueError, "overlap"):
                validate_shift(next_day, [s])

        def test_zero_duration_rejected(self):
            with self.assertRaisesRegex(ValueError, "after start"):
                validate_shift(shift("a", "x", 10, 0), [])

    unittest.main(verbosity=2)
