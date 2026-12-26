import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from manager_source_review import acknowledge_source_issue


class SourceReviewTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, role='manager', venue_id='fictional-a', staff_id='fictional-manager')
        self.queue = {'venue_id': 'fictional-a', 'is_live': False, 'recovery_items': [
            {'domain': 'orders', 'state': 'unavailable', 'requires_human_review': True}]}
        self.kw = dict(principal=self.principal, recovery_queue=self.queue, domain='orders', note='Inspect offline order projector', at_utc=datetime(2026, 12, 2, 10, tzinfo=timezone.utc))

    def test_acknowledgement_is_audit_only(self):
        event = acknowledge_source_issue(**self.kw)
        self.assertEqual(event['venue_id'], 'fictional-a')
        self.assertFalse(event['changes_source_state'])
        self.assertFalse(event['automatic_recovery'])
        self.assertEqual(self.queue['recovery_items'][0]['state'], 'unavailable')

    def test_staff_denied(self):
        self.kw['principal'] = SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a', staff_id='x')
        with self.assertRaises(PermissionError): acknowledge_source_issue(**self.kw)

    def test_cross_venue_denied(self):
        self.queue['venue_id'] = 'fictional-b'
        with self.assertRaises(ValueError): acknowledge_source_issue(**self.kw)

    def test_rejects_resolved_or_duplicate_source(self):
        self.queue['recovery_items'][0]['state'] = 'available'
        with self.assertRaises(ValueError): acknowledge_source_issue(**self.kw)
        self.queue['recovery_items'][0]['state'] = 'partial'
        self.queue['recovery_items'].append(dict(self.queue['recovery_items'][0]))
        with self.assertRaises(ValueError): acknowledge_source_issue(**self.kw)

    def test_note_and_timestamp_validation(self):
        self.kw['note'] = '  '
        with self.assertRaises(ValueError): acknowledge_source_issue(**self.kw)
        self.kw['note'] = 'Review'
        self.kw['at_utc'] = datetime(2026, 12, 2)
        with self.assertRaises(ValueError): acknowledge_source_issue(**self.kw)


if __name__ == '__main__': unittest.main()
