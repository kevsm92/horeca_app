import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from employee_shift_swap_offer import create_offer, respond_to_offer

class EmployeeShiftSwapOfferTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
        self.owner = SimpleNamespace(authenticated=True, venue_id='fictional-a', staff_id='worker-1')
        self.recipient = SimpleNamespace(authenticated=True, venue_id='fictional-a', staff_id='worker-2')
        self.publication = {'venue_id':'fictional-a','status':'published','revision':7}
        self.shift = {'id':'shift-1','venue_id':'fictional-a','staff_id':'worker-1'}
    def create(self, **kw):
        args=dict(principal=self.owner, publication=self.publication, shift=self.shift, recipient_staff_id='worker-2', expected_revision=7, offer_id='offer-1', created_at=self.now); args.update(kw); return create_offer(**args)
    def test_create_is_pending_and_never_changes_roster(self):
        offer=self.create(); self.assertEqual(offer['status'],'pending_recipient'); self.assertFalse(offer['roster_mutated']); self.assertTrue(offer['manager_review_required']); self.assertFalse(offer['notifications_sent'])
    def test_only_own_shift_and_same_venue(self):
        with self.assertRaises(PermissionError): self.create(shift={**self.shift,'staff_id':'worker-9'})
        with self.assertRaises(PermissionError): self.create(shift={**self.shift,'venue_id':'fictional-b'})
    def test_published_roster_and_revision_required(self):
        with self.assertRaises(PermissionError): self.create(publication={**self.publication,'status':'draft'})
        with self.assertRaises(ValueError): self.create(expected_revision=6)
        with self.assertRaises(ValueError): self.create(expected_revision=True)
    def test_recipient_only_can_accept_and_manager_review_remains(self):
        offer=self.create(); accepted=respond_to_offer(offer=offer,principal=self.recipient,decision='accept',expected_roster_revision=7,responded_at=self.now)
        self.assertEqual(accepted['status'],'pending_manager'); self.assertTrue(accepted['manager_review_required']); self.assertFalse(accepted['roster_mutated'])
    def test_decline_closes_offer_without_roster_mutation(self):
        offer=self.create(); declined=respond_to_offer(offer=offer,principal=self.recipient,decision='decline',expected_roster_revision=7,responded_at=self.now)
        self.assertEqual(declined['status'],'declined'); self.assertFalse(declined['manager_review_required']); self.assertFalse(declined['roster_mutated'])
    def test_wrong_recipient_cross_venue_and_stale_revision_denied(self):
        offer=self.create()
        for principal in (self.owner, SimpleNamespace(authenticated=True,venue_id='fictional-b',staff_id='worker-2')):
            with self.assertRaises(PermissionError): respond_to_offer(offer=offer,principal=principal,decision='accept',expected_roster_revision=7,responded_at=self.now)
        with self.assertRaises(ValueError): respond_to_offer(offer=offer,principal=self.recipient,decision='accept',expected_roster_revision=8,responded_at=self.now)
    def test_no_double_response_and_invalid_decision(self):
        offer=self.create(); accepted=respond_to_offer(offer=offer,principal=self.recipient,decision='accept',expected_roster_revision=7,responded_at=self.now)
        with self.assertRaises(ValueError): respond_to_offer(offer=accepted,principal=self.recipient,decision='decline',expected_roster_revision=7,responded_at=self.now)
        with self.assertRaises(ValueError): respond_to_offer(offer=offer,principal=self.recipient,decision='maybe',expected_roster_revision=7,responded_at=self.now)
    def test_timezone_required(self):
        with self.assertRaises(ValueError): self.create(created_at=datetime(2026,12,21,12))
        offer=self.create()
        with self.assertRaises(ValueError): respond_to_offer(offer=offer,principal=self.recipient,decision='accept',expected_roster_revision=7,responded_at=datetime(2026,12,21,12))
if __name__=='__main__': unittest.main()
