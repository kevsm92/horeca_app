"""Offline manager captured-sales KPI from trusted fictional settlement events.

Never equate order acceptance, authorization, or payment intent with capture.
No provider connections or HTTP exposure. The caller must supply a trusted principal.
"""
from datetime import datetime, timezone


def captured_sales_kpis(*, principal, settlements, as_of):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError('aware as_of required')
    now = as_of.astimezone(timezone.utc)
    result = {'venue_id': venue, 'as_of_utc': now.isoformat(), 'is_live': False,
              'source': 'not_connected' if settlements is None else 'trusted_mock_settlements',
              'captured_revenue': {'status': 'unavailable', 'value_cents': None, 'currency': 'EUR'}}
    if settlements is None:
        return result
    seen = set()
    total = 0
    for event in settlements:
        if not isinstance(event, dict):
            raise ValueError('invalid settlement')
        if event.get('venue_id') != venue:
            continue
        eid, state, cents, occurred = (event.get(k) for k in ('id', 'state', 'amount_cents', 'occurred_at'))
        if not isinstance(eid, str) or not eid.strip() or eid in seen:
            raise ValueError('invalid or duplicate settlement ID')
        seen.add(eid)
        if state not in ('captured', 'refunded'):
            raise ValueError('only final captured/refunded events accepted')
        if type(cents) is not int or cents < 0:
            raise ValueError('invalid integer-cent amount')
        if not isinstance(occurred, datetime) or occurred.tzinfo is None or occurred.utcoffset() is None or occurred.astimezone(timezone.utc) > now:
            raise ValueError('invalid or future settlement time')
        total += cents if state == 'captured' else -cents
    result['captured_revenue'] = {'status': 'available', 'value_cents': total, 'currency': 'EUR'}
    return result


if __name__ == '__main__':
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
            self.now = datetime(2026, 11, 28, 16, tzinfo=timezone.utc)

        def event(self, **changes):
            return {'id': 'mock-1', 'venue_id': 'fictional-a', 'state': 'captured',
                    'amount_cents': 1800, 'occurred_at': self.now, **changes}

        def test_unconnected_is_not_zero(self):
            self.assertIsNone(captured_sales_kpis(principal=self.p, settlements=None, as_of=self.now)['captured_revenue']['value_cents'])

        def test_captures_refunds_and_tenant_isolation(self):
            events = [self.event(), self.event(id='mock-2', state='refunded', amount_cents=300), self.event(id='other', venue_id='fictional-b', amount_cents=9000)]
            self.assertEqual(captured_sales_kpis(principal=self.p, settlements=events, as_of=self.now)['captured_revenue']['value_cents'], 1500)

        def test_role_denied(self):
            self.p.role = 'staff'
            with self.assertRaises(PermissionError):
                captured_sales_kpis(principal=self.p, settlements=[], as_of=self.now)

        def test_duplicate_and_invalid_events_rejected(self):
            for events in ([self.event(), self.event()], [self.event(amount_cents=True)],
                           [self.event(state='authorized')], [self.event(occurred_at=datetime(2026, 11, 29, tzinfo=timezone.utc))]):
                with self.subTest(events=events), self.assertRaises(ValueError):
                    captured_sales_kpis(principal=self.p, settlements=events, as_of=self.now)

    unittest.main()
