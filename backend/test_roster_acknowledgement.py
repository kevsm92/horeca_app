import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from roster_acknowledgement import acknowledge_roster

class RosterAcknowledgementTests(unittest.TestCase):
    def setUp(self):
        self.actor = SimpleNamespace(authenticated=True, role='staff', venue_id='fictional-a', staff_id='worker-1')
        self.pub = {'venue_id':'fictional-a','week_start':'2026-12-07','revision':2,'status':'published'}
        self.now = datetime(2026,12,2,tzinfo=timezone.utc)
    def record(self, **kw):
        return acknowledge_roster(principal=kw.get('principal',self.actor), publication=kw.get('publication',self.pub), acknowledged_at=self.now, previous_events=kw.get('previous_events',()))
    def test_explicit_revision_event(self):
        e=self.record(); self.assertEqual(e['revision'],2); self.assertFalse(e['proves_attendance']); self.assertFalse(e['notifications_sent'])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): self.record(previous_events=[self.record()])
    def test_new_revision_is_distinct(self):
        e=self.record(); p={**self.pub,'revision':3}; self.assertEqual(self.record(publication=p,previous_events=[e])['revision'],3)
    def test_tenant_rejected(self):
        with self.assertRaises(PermissionError): self.record(publication={**self.pub,'venue_id':'fictional-b'})
    def test_unpublished_rejected(self):
        with self.assertRaises(ValueError): self.record(publication={**self.pub,'status':'draft'})
    def test_unauthenticated_rejected(self):
        with self.assertRaises(PermissionError): self.record(principal=SimpleNamespace(authenticated=False))
    def test_manager_cannot_ack_without_staff_identity(self):
        with self.assertRaises(PermissionError): self.record(principal=SimpleNamespace(authenticated=True,role='manager',venue_id='fictional-a'))
    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError): acknowledge_roster(principal=self.actor,publication=self.pub,acknowledged_at=datetime(2026,12,2))
if __name__=='__main__': unittest.main()
