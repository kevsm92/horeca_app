import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from shift_swap_consent import submit_swap_proposal, respond_to_swap_proposal, withdraw_swap_proposal


class ShiftSwapConsentTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 27, 1, tzinfo=timezone.utc)
        self.employee = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1", actor_id="a1")
        self.peer = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s2", actor_id="a2")
        self.manager = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="m1", actor_id="m1")
        self.snapshot = {"venue_id": "v1", "status": "published", "revision": 8}
        self.shifts = [
            {"shift_id": "sh1", "venue_id": "v1", "staff_id": "s1", "status": "published",
             "starts_at": self.now + timedelta(days=1), "ends_at": self.now + timedelta(days=1, hours=8)},
            {"shift_id": "sh2", "venue_id": "v1", "staff_id": "s2", "status": "scheduled",
             "starts_at": self.now + timedelta(days=2), "ends_at": self.now + timedelta(days=2, hours=8)},
        ]

    def submit(self):
        return submit_swap_proposal(principal=self.employee, snapshot=self.snapshot,
            shifts=self.shifts, proposal_id="p1", event_id="e1",
            offered_shift_id="sh1", requested_shift_id="sh2", occurred_at=self.now)

    def test_submit_requires_peer_consent_and_does_not_mutate_roster(self):
        proposal, event = self.submit()
        self.assertEqual(proposal["status"], "pending_peer_consent")
        self.assertEqual(proposal["roster_revision"], 8)
        self.assertEqual(event["action"], "submitted")
        self.assertEqual(self.shifts[0]["staff_id"], "s1")
        self.assertNotIn("staff_id", proposal)

    def test_only_invited_peer_can_consent(self):
        proposal, _ = self.submit()
        with self.assertRaises(PermissionError):
            respond_to_swap_proposal(proposal=proposal, principal=self.employee,
                decision="consent", expected_revision=1, event_id="e2", occurred_at=self.now)
        updated, event = respond_to_swap_proposal(proposal=proposal, principal=self.peer,
            decision="consent", expected_revision=1, event_id="e2", occurred_at=self.now)
        self.assertEqual(updated["status"], "pending_manager_review")
        self.assertEqual(event["action"], "peer_consent")

    def test_peer_decline_ends_proposal(self):
        proposal, _ = self.submit()
        updated, _ = respond_to_swap_proposal(proposal=proposal, principal=self.peer,
            decision="decline", expected_revision=1, event_id="e2", occurred_at=self.now)
        self.assertEqual(updated["status"], "rejected")

    def test_cross_venue_and_unpublished_roster_rejected(self):
        other = SimpleNamespace(**{**vars(self.employee), "venue_id": "v2"})
        with self.assertRaises(PermissionError):
            submit_swap_proposal(principal=other, snapshot=self.snapshot, shifts=self.shifts,
                proposal_id="p", event_id="e", offered_shift_id="sh1",
                requested_shift_id="sh2", occurred_at=self.now)
        with self.assertRaises(ValueError):
            submit_swap_proposal(principal=self.employee,
                snapshot={**self.snapshot, "status": "draft"}, shifts=self.shifts,
                proposal_id="p", event_id="e", offered_shift_id="sh1",
                requested_shift_id="sh2", occurred_at=self.now)

    def test_foreign_shift_and_non_owner_offer_rejected(self):
        foreign = [dict(self.shifts[0]), dict(self.shifts[1], venue_id="v2")]
        with self.assertRaises(PermissionError):
            submit_swap_proposal(principal=self.employee, snapshot=self.snapshot, shifts=foreign,
                proposal_id="p", event_id="e", offered_shift_id="sh1",
                requested_shift_id="sh2", occurred_at=self.now)
        with self.assertRaises(PermissionError):
            submit_swap_proposal(principal=self.peer, snapshot=self.snapshot, shifts=self.shifts,
                proposal_id="p", event_id="e", offered_shift_id="sh1",
                requested_shift_id="sh2", occurred_at=self.now)

    def test_stale_revision_and_double_response_rejected(self):
        proposal, _ = self.submit()
        with self.assertRaises(RuntimeError):
            respond_to_swap_proposal(proposal=proposal, principal=self.peer,
                decision="consent", expected_revision=0, event_id="e2", occurred_at=self.now)
        updated, _ = respond_to_swap_proposal(proposal=proposal, principal=self.peer,
            decision="consent", expected_revision=1, event_id="e2", occurred_at=self.now)
        with self.assertRaises(ValueError):
            respond_to_swap_proposal(proposal=updated, principal=self.peer,
                decision="decline", expected_revision=2, event_id="e3", occurred_at=self.now)

    def test_proposer_can_withdraw_only_before_peer_response(self):
        proposal, _ = self.submit()
        updated, event = withdraw_swap_proposal(proposal=proposal, principal=self.employee,
            expected_revision=1, event_id="e2", occurred_at=self.now)
        self.assertEqual(updated["status"], "withdrawn")
        self.assertEqual(event["action"], "withdrawn")
        with self.assertRaises(ValueError):
            withdraw_swap_proposal(proposal=updated, principal=self.employee,
                expected_revision=2, event_id="e3", occurred_at=self.now)

    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            self.submit_bad_time()

    def submit_bad_time(self):
        return submit_swap_proposal(principal=self.employee, snapshot=self.snapshot,
            shifts=self.shifts, proposal_id="p", event_id="e",
            offered_shift_id="sh1", requested_shift_id="sh2",
            occurred_at=datetime(2026, 12, 27, 1))


if __name__ == "__main__":
    unittest.main()
