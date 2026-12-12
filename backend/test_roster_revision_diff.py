import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from roster_revision_diff import compare_roster_revisions

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
P = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a')

def shift(id='s1', **updates):
    return dict(id=id, venue_id='fictional-a', staff_id='fictional-worker', station='bar', start_utc=NOW, end_utc=NOW+timedelta(hours=4), **updates)

def snap(revision, shifts):
    return dict(venue_id='fictional-a', revision=revision, shifts=shifts)

class DiffTests(unittest.TestCase):
    def test_add_remove_change_and_unchanged(self):
        old = snap(1, [shift('a'), shift('b'), shift('c')])
        changed = shift('b'); changed['station'] = 'kitchen'
        new = snap(2, [shift('a'), changed, shift('d')])
        result = compare_roster_revisions(principal=P, before=old, after=new)
        self.assertEqual((result['added_shift_ids'], result['removed_shift_ids'], result['changed_shift_ids']), (['d'], ['c'], ['b']))
        self.assertFalse(result['published'])
        self.assertEqual(result['actual_presence'], 'unknown')

    def test_tenant_and_role_denied(self):
        with self.assertRaises(PermissionError):
            compare_roster_revisions(principal=SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a'), before=snap(1, []), after=snap(2, []))
        with self.assertRaises(ValueError):
            compare_roster_revisions(principal=P, before=snap(1, []), after=snap(2, [dict(shift(), venue_id='fictional-b')]))

    def test_invalid_revision_and_duplicate(self):
        for after in (snap(1, []), snap(2, [shift(), shift()]), snap(2, [dict(shift(), end_utc=NOW)])):
            with self.assertRaises(ValueError):
                compare_roster_revisions(principal=P, before=snap(1, []), after=after)

    def test_same_instant_different_timezone_not_changed(self):
        from datetime import timedelta as td, timezone as tz
        other = shift(); other['start_utc'] = NOW.astimezone(tz(td(hours=1)))
        other['end_utc'] = (NOW+td(hours=4)).astimezone(tz(td(hours=1)))
        self.assertEqual(compare_roster_revisions(principal=P, before=snap(1,[shift()]), after=snap(2,[other]))['changed_shift_ids'], [])

if __name__ == '__main__':
    unittest.main()
