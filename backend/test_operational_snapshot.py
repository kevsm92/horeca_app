import unittest
from datetime import datetime, timezone
from operational_snapshot import build_snapshot

NOW = datetime(2026, 12, 2, 5, tzinfo=timezone.utc)

class SnapshotTests(unittest.TestCase):
    def test_isolation_and_missing(self):
        result = build_snapshot('a', {'accepted_orders': [
            {'id': '1', 'venue_id': 'a'}, {'id': '2', 'venue_id': 'b'}],
            'open_tickets': []}, NOW)
        self.assertEqual(result['metrics']['accepted_orders']['value'], 1)
        self.assertEqual(result['metrics']['open_tickets']['value'], 0)
        self.assertEqual(result['metrics']['occupied_tables'], {'status': 'unavailable', 'value': None})
        self.assertEqual(result['data_kind'], 'offline_snapshot')

    def test_rejects_bad_data(self):
        for rows in ({'accepted_orders': [{'id': 'x'}]},
                     {'accepted_orders': [{'id': 'x', 'venue_id': 'a'}]*2},
                     {'sales': []}):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                build_snapshot('a', rows, NOW)
        with self.assertRaises(ValueError):
            build_snapshot('a', {}, datetime(2026, 12, 2))

if __name__ == '__main__':
    unittest.main()
