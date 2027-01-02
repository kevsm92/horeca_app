"""Offline manager roster publication freshness; no attendance or notification inference."""
from datetime import date


def publication_status(db, *, principal, monday: date):
    if (not getattr(principal, 'authenticated', False)
            or getattr(principal, 'role', None) not in ('manager', 'owner')
            or not getattr(principal, 'venue_id', None)):
        raise PermissionError('authenticated manager required')
    if type(monday) is not date or monday.weekday() != 0:
        raise ValueError('Monday date required')
    venue = principal.venue_id
    draft = db.execute('SELECT revision FROM roster_versions WHERE venue_id=? AND week_monday=?',
                       (venue, monday.isoformat())).fetchone()
    published = db.execute('SELECT published_revision FROM roster_publications WHERE venue_id=? AND week_monday=?',
                           (venue, monday.isoformat())).fetchone()
    draft_rev = draft[0] if draft else None
    published_rev = published[0] if published else None
    if published_rev is not None and (draft_rev is None or published_rev > draft_rev):
        raise ValueError('inconsistent roster publication state')
    state = ('no_draft' if draft_rev is None else
             'unpublished' if published_rev is None else
             'current' if draft_rev == published_rev else 'stale')
    return {'week_monday': monday.isoformat(), 'draft_revision': draft_rev,
            'published_revision': published_rev, 'publication_state': state,
            'notifications_sent': False, 'attendance_inferred': False}


if __name__ == '__main__':
    import sqlite3
    import unittest
    from types import SimpleNamespace

    class PublicationStatusTests(unittest.TestCase):
        def setUp(self):
            self.db = sqlite3.connect(':memory:')
            self.db.execute('CREATE TABLE roster_versions (venue_id TEXT, week_monday TEXT, revision INTEGER)')
            self.db.execute('CREATE TABLE roster_publications (venue_id TEXT, week_monday TEXT, published_revision INTEGER)')
            self.manager = SimpleNamespace(authenticated=True, role='manager', venue_id='venue-a')
            self.monday = date(2026, 11, 30)

        def status(self):
            return publication_status(self.db, principal=self.manager, monday=self.monday)

        def test_lifecycle_and_no_attendance_inference(self):
            self.assertEqual(self.status()['publication_state'], 'no_draft')
            self.db.execute("INSERT INTO roster_versions VALUES ('venue-a','2026-11-30',1)")
            self.assertEqual(self.status()['publication_state'], 'unpublished')
            self.db.execute("INSERT INTO roster_publications VALUES ('venue-a','2026-11-30',1)")
            self.assertEqual(self.status()['publication_state'], 'current')
            self.db.execute("UPDATE roster_versions SET revision=2")
            self.assertEqual(self.status()['publication_state'], 'stale')
            self.assertFalse(self.status()['attendance_inferred'])
            self.assertFalse(self.status()['notifications_sent'])

        def test_other_venue_is_invisible(self):
            self.db.execute("INSERT INTO roster_versions VALUES ('venue-b','2026-11-30',3)")
            self.assertEqual(self.status()['publication_state'], 'no_draft')

        def test_reject_unauthorized_and_bad_week(self):
            self.manager.role = 'staff'
            with self.assertRaises(PermissionError): self.status()
            self.manager.role = 'manager'
            with self.assertRaises(ValueError): publication_status(self.db, principal=self.manager, monday=date(2026,12,1))

        def test_corrupt_publication_rejected(self):
            self.db.execute("INSERT INTO roster_publications VALUES ('venue-a','2026-11-30',4)")
            with self.assertRaises(ValueError): self.status()

    unittest.main()
