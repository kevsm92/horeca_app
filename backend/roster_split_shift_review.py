"""Offline manager-only review of separated same-day shift blocks (not a violation finding)."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def split_shift_review(*, principal, shifts, venue_timezone, minimum_gap_minutes=60):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if type(minimum_gap_minutes) is not int or not 1 <= minimum_gap_minutes <= 1440:
        raise ValueError('invalid review threshold')
    try:
        zone = ZoneInfo(venue_timezone)
    except (TypeError, KeyError, ValueError):
        raise ValueError('invalid venue timezone') from None
    if not isinstance(shifts, list):
        raise ValueError('shifts must be a list')
    by_staff = {}
    for shift in shifts:
        if not isinstance(shift, dict) or shift.get('venue_id') != venue:
            raise ValueError('cross-venue or invalid shift')
        staff = shift.get('staff_id')
        if not isinstance(staff, str) or not staff.strip():
            raise ValueError('invalid staff')
        start, end = shift.get('starts_at'), shift.get('ends_at')
        if not isinstance(start, datetime) or not isinstance(end, datetime) or any(t.tzinfo is None or t.utcoffset() is None for t in (start, end)):
            raise ValueError('aware shift times required')
        if end.astimezone(timezone.utc) <= start.astimezone(timezone.utc):
            raise ValueError('invalid shift interval')
        by_staff.setdefault(staff, []).append((start.astimezone(timezone.utc), end.astimezone(timezone.utc)))
    findings = []
    for staff, blocks in sorted(by_staff.items()):
        blocks.sort()
        for (start_a, end_a), (start_b, end_b) in zip(blocks, blocks[1:]):
            if start_b < end_a:
                raise ValueError('overlapping shifts require resolution first')
            gap = int((start_b - end_a).total_seconds() // 60)
            if gap >= minimum_gap_minutes and end_a.astimezone(zone).date() == start_b.astimezone(zone).date():
                findings.append({'staff_id': staff, 'local_date': start_b.astimezone(zone).date().isoformat(),
                                 'gap_minutes': gap, 'status': 'human_review', 'is_violation': False})
    return {'venue_id': venue, 'is_live': False, 'findings': findings, 'finding_count': len(findings)}


if __name__ == '__main__':
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
            self.shifts = [dict(venue_id='fictional-a', staff_id='fictional-worker',
                                starts_at=datetime(2026, 12, 1, h, tzinfo=timezone.utc),
                                ends_at=datetime(2026, 12, 1, h + 2, tzinfo=timezone.utc)) for h in (8, 13)]

        def test_detects_review_not_violation(self):
            r = split_shift_review(principal=self.p, shifts=self.shifts, venue_timezone='Europe/Brussels')
            self.assertEqual(r['finding_count'], 1)
            self.assertEqual(r['findings'][0]['gap_minutes'], 180)
            self.assertFalse(r['findings'][0]['is_violation'])
            self.assertFalse(r['is_live'])

        def test_tenant_and_role(self):
            with self.assertRaises(PermissionError):
                split_shift_review(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), shifts=self.shifts, venue_timezone='Europe/Brussels')
            self.shifts[1]['venue_id'] = 'fictional-b'
            with self.assertRaises(ValueError):
                split_shift_review(principal=self.p, shifts=self.shifts, venue_timezone='Europe/Brussels')

        def test_threshold_and_overlap(self):
            self.assertEqual(split_shift_review(principal=self.p, shifts=self.shifts, venue_timezone='Europe/Brussels', minimum_gap_minutes=200)['finding_count'], 0)
            self.shifts[1]['starts_at'] = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
            with self.assertRaises(ValueError):
                split_shift_review(principal=self.p, shifts=self.shifts, venue_timezone='Europe/Brussels')

        def test_invalid_times(self):
            self.shifts[0]['starts_at'] = datetime(2026, 12, 1, 8)
            with self.assertRaises(ValueError):
                split_shift_review(principal=self.p, shifts=self.shifts, venue_timezone='Europe/Brussels')

    unittest.main(verbosity=2)
