import unittest
from types import SimpleNamespace
from roster_availability_review import review_availability

class Tests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.shift = dict(id='shift-1', venue_id='fictional-a', staff_id='fictional-worker', start_utc='2026-11-30T09:00:00+00:00', end_utc='2026-11-30T12:00:00+00:00')
        self.snapshot = dict(venue_id='fictional-a', shifts=[self.shift])
        self.block = dict(venue_id='fictional-a', staff_id='fictional-worker', start_utc='2026-11-30T11:00:00+01:00', end_utc='2026-11-30T13:00:00+01:00')
    def run_review(self, **changes):
        args = dict(principal=self.manager, snapshot=self.snapshot, unavailable=[self.block]); args.update(changes)
        return review_availability(**args)
    def test_timezone_overlap_advisory(self):
        r = self.run_review()
        self.assertEqual(r['conflicts'], [{'shift_id':'shift-1','staff_id':'fictional-worker','reason':'availability_overlap'}])
        self.assertTrue(r['advisory_only']); self.assertFalse(r['persisted'])
    def test_adjacent_is_not_overlap(self):
        self.assertEqual(self.run_review(unavailable=[dict(self.block, start_utc='2026-11-30T13:00:00+00:00', end_utc='2026-11-30T14:00:00+00:00')])['conflicts'], [])
    def test_denied(self):
        for principal in [SimpleNamespace(authenticated=True,role='staff',venue_id='fictional-a'), SimpleNamespace(authenticated=False,role='manager',venue_id='fictional-a'),SimpleNamespace(authenticated=True,role='manager',venue_id='fictional-b')]:
            with self.assertRaises(PermissionError): self.run_review(principal=principal)
    def test_foreign_and_malformed(self):
        for block in [dict(self.block,venue_id='fictional-b'),dict(self.block,start_utc='2026-11-30T09:00:00'),dict(self.block,end_utc='2026-11-30T09:00:00+00:00')]:
            with self.assertRaises(ValueError): self.run_review(unavailable=[block])
    def test_duplicate_shift_rejected(self):
        with self.assertRaises(ValueError): self.run_review(snapshot=dict(self.snapshot,shifts=[self.shift,self.shift]))

if __name__ == '__main__': unittest.main()
