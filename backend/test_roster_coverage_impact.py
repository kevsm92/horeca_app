import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from roster_coverage_impact import preview_coverage_impact


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
        self.start = datetime(2026, 11, 30, 8, tzinfo=timezone.utc)
        self.end = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        self.shift = {'id': 's1', 'venue_id': 'fictional-a', 'station': 'bar',
                      'start_utc': self.start, 'end_utc': self.end}
        self.old = {'venue_id': 'fictional-a', 'week_start': '2026-11-30', 'shifts': [self.shift]}
        self.new = {'venue_id': 'fictional-a', 'week_start': '2026-11-30', 'shifts': []}

    def run_preview(self, **overrides):
        args = dict(principal=self.p, before=self.old, after=self.new,
                    window_start=self.start, window_end=self.end, stations=['bar'])
        args.update(overrides)
        return preview_coverage_impact(**args)

    def test_removed_shift_creates_gap_without_mutation(self):
        result = self.run_preview()
        self.assertEqual(len(result['changes']), 1)
        self.assertEqual(result['changes'][0]['before_uncovered'], [])
        self.assertEqual(result['changes'][0]['after_uncovered'][0]['start'], self.start.isoformat())
        self.assertFalse(result['persisted'])
        self.assertEqual(self.old['shifts'], [self.shift])
        self.assertEqual(result['presence'], 'unknown')

    def test_unchanged_has_no_impact(self):
        self.assertEqual(self.run_preview(after=self.old)['changes'], [])

    def test_auth_and_tenant_guards(self):
        for p in (SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'),
                  SimpleNamespace(authenticated=False, role='manager', venue_id='fictional-a')):
            with self.assertRaises(PermissionError):
                self.run_preview(principal=p)
        with self.assertRaises(PermissionError):
            self.run_preview(after=dict(self.new, venue_id='fictional-b'))
        with self.assertRaises(PermissionError):
            self.run_preview(after=dict(self.new, shifts=[dict(self.shift, venue_id='fictional-b')]))

    def test_invalid_revision_and_duplicate(self):
        with self.assertRaises(ValueError):
            self.run_preview(after=dict(self.new, week_start='2026-12-07'))
        with self.assertRaises(ValueError):
            self.run_preview(after=dict(self.old, shifts=[self.shift, self.shift]))


if __name__ == '__main__':
    unittest.main(verbosity=2)
