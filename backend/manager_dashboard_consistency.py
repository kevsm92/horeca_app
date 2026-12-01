"""Offline manager KPI consistency diagnostics. Unknown metrics never become zero."""
from datetime import datetime

COUNTS = ('scheduled_staff', 'clocked_in_staff', 'accepted_orders', 'open_tickets', 'occupied_tables', 'upcoming_reservations', 'seated_reservations')
MONEY = ('accepted_order_value', 'captured_revenue')


def dashboard_consistency(*, principal, dashboard):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager access required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(dashboard, dict) or dashboard.get('venue_id') != venue or dashboard.get('is_live') is not False or dashboard.get('source') != 'offline_trusted_snapshots':
        raise ValueError('untrusted dashboard')
    try:
        stamp = datetime.fromisoformat(dashboard['as_of_utc'])
    except (KeyError, TypeError, ValueError):
        raise ValueError('invalid timestamp') from None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError('aware timestamp required')
    metrics = dashboard.get('metrics')
    if not isinstance(metrics, dict) or set(metrics) != set(COUNTS + MONEY):
        raise ValueError('incomplete KPI contract')
    values = {}
    for key in COUNTS + MONEY:
        item = metrics[key]
        if not isinstance(item, dict) or item.get('status') not in ('available', 'unavailable'):
            raise ValueError('invalid metric state')
        field = 'value_cents' if key in MONEY else 'value'
        other = 'value' if key in MONEY else 'value_cents'
        value = item.get(field)
        if item['status'] == 'unavailable':
            if value is not None or item.get(other) is not None:
                raise ValueError('unavailable KPI contains value')
            values[key] = None
        else:
            if type(value) is not int or value < 0 or item.get(other) is not None:
                raise ValueError('available KPI must be nonnegative integer in correct unit')
            values[key] = value
    issues = []
    if values['clocked_in_staff'] is not None and values['scheduled_staff'] is not None and values['clocked_in_staff'] > values['scheduled_staff']:
        issues.append('presence_exceeds_scheduled_review')
    if values['captured_revenue'] is not None and values['accepted_order_value'] is not None and values['captured_revenue'] > values['accepted_order_value']:
        issues.append('captured_exceeds_accepted_review')
    return {'venue_id': venue, 'as_of_utc': dashboard['as_of_utc'], 'is_live': False,
            'source': 'offline_consistency_diagnostics', 'review_flags': issues,
            'requires_human_review': bool(issues),
            'missing_metrics': [k for k, v in values.items() if v is None]}


if __name__ == '__main__':
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
            self.d = {'venue_id': 'fictional-a', 'as_of_utc': '2026-12-01T20:00:00+00:00',
                      'is_live': False, 'source': 'offline_trusted_snapshots',
                      'metrics': {k: {'status': 'unavailable', 'value': None} for k in COUNTS + MONEY}}

        def test_unknown_not_zero(self):
            result = dashboard_consistency(principal=self.p, dashboard=self.d)
            self.assertEqual(len(result['missing_metrics']), 9)
            self.assertFalse(result['requires_human_review'])

        def test_review_flags_not_sanctions(self):
            for k, v in [('scheduled_staff', 1), ('clocked_in_staff', 2)]:
                self.d['metrics'][k] = {'status': 'available', 'value': v}
            self.assertEqual(dashboard_consistency(principal=self.p, dashboard=self.d)['review_flags'],
                             ['presence_exceeds_scheduled_review'])

        def test_money_in_cents(self):
            self.d['metrics']['accepted_order_value'] = {'status': 'available', 'value_cents': 100}
            self.d['metrics']['captured_revenue'] = {'status': 'available', 'value_cents': 101}
            self.assertIn('captured_exceeds_accepted_review',
                          dashboard_consistency(principal=self.p, dashboard=self.d)['review_flags'])

        def test_reject_cross_venue_and_staff(self):
            with self.assertRaises(ValueError):
                dashboard_consistency(principal=SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-b'), dashboard=self.d)
            with self.assertRaises(PermissionError):
                dashboard_consistency(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), dashboard=self.d)

        def test_reject_bool_negative_and_unavailable_value(self):
            for item in ({'status': 'available', 'value': True}, {'status': 'available', 'value': -1}, {'status': 'unavailable', 'value': 0}):
                self.d['metrics']['scheduled_staff'] = item
                with self.assertRaises(ValueError):
                    dashboard_consistency(principal=self.p, dashboard=self.d)

    unittest.main(verbosity=2)
