"""Offline manager-only KPI source watermark gate; no live telemetry."""
from datetime import datetime, timedelta, timezone


def source_watermarks(*, principal, as_of, observations, max_age_seconds=300):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authorization required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError('aware as_of required')
    if type(max_age_seconds) is not int or not 1 <= max_age_seconds <= 86400:
        raise ValueError('invalid freshness threshold')
    if not isinstance(observations, dict) or set(observations) - {'staff', 'orders', 'kitchen', 'tables', 'reservations'}:
        raise ValueError('unknown source')
    now = as_of.astimezone(timezone.utc)
    result = {}
    for domain in ('staff', 'orders', 'kitchen', 'tables', 'reservations'):
        record = observations.get(domain)
        if record is None:
            result[domain] = {'status': 'unavailable', 'observed_at_utc': None, 'age_seconds': None}
            continue
        if not isinstance(record, dict) or record.get('venue_id') != venue:
            raise ValueError('untrusted source venue')
        observed = record.get('observed_at')
        if not isinstance(observed, datetime) or observed.tzinfo is None or observed.utcoffset() is None:
            raise ValueError('aware observation required')
        stamp = observed.astimezone(timezone.utc)
        if stamp > now:
            raise ValueError('future observation cannot establish freshness')
        age = int((now - stamp).total_seconds())
        result[domain] = {'status': 'fresh' if now - stamp <= timedelta(seconds=max_age_seconds) else 'stale',
                          'observed_at_utc': stamp.isoformat(), 'age_seconds': age}
    return {'venue_id': venue, 'as_of_utc': now.isoformat(), 'is_live': False,
            'source': 'offline_observation_metadata', 'watermarks': result}


if __name__ == '__main__':
    import unittest
    from types import SimpleNamespace

    class Tests(unittest.TestCase):
        def setUp(self):
            self.p = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')
            self.now = datetime(2026, 11, 29, 9, tzinfo=timezone.utc)

        def test_missing_not_fresh(self):
            r = source_watermarks(principal=self.p, as_of=self.now, observations={})
            self.assertEqual(r['watermarks']['orders']['status'], 'unavailable')
            self.assertFalse(r['is_live'])

        def test_fresh_and_stale(self):
            obs = {'orders': {'venue_id': 'fictional-a', 'observed_at': self.now - timedelta(seconds=300)},
                   'kitchen': {'venue_id': 'fictional-a', 'observed_at': self.now - timedelta(seconds=301)}}
            r = source_watermarks(principal=self.p, as_of=self.now, observations=obs)
            self.assertEqual(r['watermarks']['orders']['status'], 'fresh')
            self.assertEqual(r['watermarks']['kitchen']['status'], 'stale')

        def test_cross_venue_rejected(self):
            with self.assertRaises(ValueError):
                source_watermarks(principal=self.p, as_of=self.now, observations={'orders': {'venue_id': 'fictional-b', 'observed_at': self.now}})

        def test_future_and_naive_rejected(self):
            for stamp in (self.now + timedelta(seconds=1), self.now.replace(tzinfo=None)):
                with self.assertRaises(ValueError):
                    source_watermarks(principal=self.p, as_of=self.now, observations={'orders': {'venue_id': 'fictional-a', 'observed_at': stamp}})

        def test_manager_gate(self):
            with self.assertRaises(PermissionError):
                source_watermarks(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), as_of=self.now, observations={})

        def test_unknown_source_and_threshold(self):
            with self.assertRaises(ValueError):
                source_watermarks(principal=self.p, as_of=self.now, observations={'payroll': None})
            with self.assertRaises(ValueError):
                source_watermarks(principal=self.p, as_of=self.now, observations={}, max_age_seconds=True)

    unittest.main(verbosity=2)
