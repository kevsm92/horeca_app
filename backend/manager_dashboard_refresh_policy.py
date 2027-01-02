"""Offline manager dashboard refresh guidance; never performs network requests."""
from datetime import datetime, timezone

DOMAINS = ('staff', 'orders', 'kitchen', 'tables', 'reservations')


def refresh_plan(*, principal, as_of, source_watermarks, visible, requested):
    """Return manual-refresh hints, never a live-data assertion."""
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError('aware as_of required')
    if not isinstance(visible, bool) or not isinstance(requested, bool):
        raise ValueError('boolean visibility and request required')
    if not isinstance(source_watermarks, dict) or set(source_watermarks) != set(DOMAINS):
        raise ValueError('all source domains required')
    result = []
    now = as_of.astimezone(timezone.utc)
    for domain in DOMAINS:
        watermark = source_watermarks[domain]
        if watermark is not None:
            if not isinstance(watermark, datetime) or watermark.tzinfo is None or watermark.utcoffset() is None:
                raise ValueError('aware watermark required')
            watermark = watermark.astimezone(timezone.utc)
            if watermark > now:
                raise ValueError('future watermark')
        age_seconds = None if watermark is None else int((now - watermark).total_seconds())
        status = 'unknown' if age_seconds is None else ('stale' if age_seconds > 300 else 'recent')
        result.append({'domain': domain, 'status': status, 'age_seconds': age_seconds,
                       'refresh_allowed': visible and requested})
    return {'venue_id': venue, 'as_of_utc': now.isoformat(), 'is_live': False,
            'mode': 'manual_refresh_only', 'sources': result}


if __name__ == '__main__':
    import unittest
    from datetime import timedelta
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.now = datetime(2026, 12, 1, 13, tzinfo=timezone.utc)
            self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
            self.sources = dict.fromkeys(DOMAINS)

        def plan(self, **kw):
            args = dict(principal=self.p, as_of=self.now, source_watermarks=self.sources,
                        visible=True, requested=True)
            args.update(kw)
            return refresh_plan(**args)

        def test_unknown_not_live(self):
            r = self.plan()
            self.assertFalse(r['is_live'])
            self.assertTrue(all(x['status'] == 'unknown' and x['age_seconds'] is None for x in r['sources']))

        def test_stale_boundary_and_hidden_pause(self):
            self.sources['orders'] = self.now - timedelta(seconds=301)
            self.sources['staff'] = self.now - timedelta(seconds=300)
            r = self.plan(visible=False)
            self.assertEqual([x['status'] for x in r['sources'][:2]], ['recent', 'stale'])
            self.assertTrue(all(not x['refresh_allowed'] for x in r['sources']))

        def test_auth(self):
            with self.assertRaises(PermissionError):
                self.plan(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'))
            with self.assertRaises(PermissionError):
                self.plan(principal=SimpleNamespace(authenticated=True, role='manager', venue_id=''))

        def test_invalid_watermarks(self):
            self.sources['orders'] = self.now + timedelta(seconds=1)
            with self.assertRaises(ValueError):
                self.plan()
            self.sources['orders'] = datetime(2026, 12, 1, 12)
            with self.assertRaises(ValueError):
                self.plan()

        def test_missing_domain(self):
            self.sources.pop('staff')
            with self.assertRaises(ValueError):
                self.plan()

    unittest.main(verbosity=2)
