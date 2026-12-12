import unittest
from types import SimpleNamespace
from roster_week_copy import prepare_next_week_draft


class CopyWeekTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, role='manager', venue_id='A')
        self.source = {'venue_id': 'A', 'week_start': '2026-11-23', 'status': 'published', 'shifts': [
            {'id': 's1', 'venue_id': 'A', 'staff_id': 'fictional-1', 'station': 'bar',
             'start_utc': '2026-11-23T08:00:00+00:00', 'end_utc': '2026-11-23T12:00:00+00:00',
             'clocked_in': True}]}

    def call(self, **changes):
        args = dict(principal=self.principal, source=self.source, target_week_start='2026-11-30')
        args.update(changes)
        return prepare_next_week_draft(**args)

    def test_copy_is_draft_and_drops_presence(self):
        result = self.call()
        self.assertEqual(result['status'], 'draft')
        self.assertEqual(result['shifts'][0]['start_utc'], '2026-11-30T08:00:00+00:00')
        self.assertNotIn('clocked_in', result['shifts'][0])
        self.assertNotEqual(result['shifts'][0]['id'], 's1')
        self.assertTrue(self.source['shifts'][0]['clocked_in'])

    def test_rejects_unauthorized_or_foreign(self):
        for role, authenticated in [('staff', True), ('manager', False)]:
            with self.assertRaises(PermissionError):
                self.call(principal=SimpleNamespace(role=role, authenticated=authenticated, venue_id='A'))
        with self.assertRaises(PermissionError):
            self.call(principal=SimpleNamespace(role='manager', authenticated=True, venue_id='B'))

    def test_rejects_wrong_week_and_unpublished(self):
        with self.assertRaises(ValueError):
            self.call(target_week_start='2026-12-07')
        with self.assertRaises(ValueError):
            self.call(source={**self.source, 'status': 'draft'})

    def test_rejects_cross_venue_and_naive(self):
        for change in [{'venue_id': 'B'}, {'start_utc': '2026-11-23T08:00:00'}]:
            source = {**self.source, 'shifts': [{**self.source['shifts'][0], **change}]}
            with self.assertRaises(ValueError):
                self.call(source=source)


if __name__ == '__main__':
    unittest.main()
