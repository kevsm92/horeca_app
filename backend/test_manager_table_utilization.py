import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from manager_table_utilization import table_utilization

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)
MANAGER = SimpleNamespace(authenticated=True, role='manager', venue_id='v1')

def table(id, venue='v1', guests=0):
    return dict(id=id, venue_id=venue, capacity=4, seated_guests=guests, occupied=guests > 0, observed_at=NOW)

class UtilizationTests(unittest.TestCase):
    def run_metric(self, records, principal=MANAGER):
        return table_utilization(principal=principal, tables=records, as_of=NOW)

    def test_fraction_and_tenant_isolation(self):
        result = self.run_metric([table('a', guests=2), table('b'), table('foreign', 'v2', 4)])
        self.assertEqual((result['occupied'], result['total'], result['basis_points']), (1, 2, 5000))
        self.assertFalse(result['is_live'])

    def test_missing_is_not_zero(self):
        self.assertIsNone(self.run_metric(None)['basis_points'])
        self.assertIsNone(self.run_metric([])['basis_points'])

    def test_manager_only(self):
        for p in (SimpleNamespace(authenticated=False, role='manager', venue_id='v1'), SimpleNamespace(authenticated=True, role='staff', venue_id='v1')):
            with self.assertRaises(PermissionError): self.run_metric([], p)

    def test_rejects_bad_snapshot(self):
        for records in ([table('a'), table('a')], [dict(table('a'), occupied=True)], [dict(table('a'), observed_at=NOW + timedelta(seconds=1))], [dict(table('a'), capacity=True)]):
            with self.assertRaises(ValueError): self.run_metric(records)

if __name__ == '__main__': unittest.main()
