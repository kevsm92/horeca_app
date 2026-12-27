import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from employee_shift_swap_offer import create_offer, respond_to_offer, review_offer

class EmployeeShiftSwapOfferTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
        self.owner = SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id="worker-1", actor_id="employee-1")
        self.recipient = SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id="worker-2")
        self.publication = {"venue_id":"fictional-a","status":"published","revision":7}
        self.shift = {"id":"shift-1","venue_id":"fictional-a","staff_id":"worker-1"}

    def create(self, **kw):
        args = dict(principal=self.owner, publication=self.publication, shift=self.shift,
                    recipient_staff_id="worker-2", expected_revision=7, offer_id="offer-1",
                    created_at=self.now)
        args.update(kw)
        return create_offer(**args)

    def test_create_is_pending_and_never_changes_roster(self):
        offer = self.create()
        self.assertEqual(offer["status"], "pending_recipient")
        self.assertFalse(offer["roster_mutated"])
        self.assertTrue(offer["manager_review_required"])
        self.assertFalse(offer["notifications_sent"])

    def test_only_own_shift_and_same_venue(self):
        with self.assertRaises(PermissionError):
            self.create(shift={**self.shift, "staff_id":"worker-9"})
        with self.assertRaises(PermissionError):
            self.create(shift={**self.shift, "venue_id":"fictional-b"})

    def test_published_roster_and_revision_required(self):
        with self.assertRaises(PermissionError):
            self.create(publication={**self.publication, "status":"draft"})
        with self.assertRaises(ValueError):
            self.create(expected_revision=6)
        with self.assertRaises(ValueError):
            self.create(expected_revision=True)

    def test_recipient_only_can_accept_and_manager_review_remains(self):
        offer = self.create()
        accepted = respond_to_offer(offer=offer, principal=self.recipient, decision="accept",
                                    expected_roster_revision=7, responded_at=self.now)
        self.assertEqual(accepted["status"], "pending_manager")
        self.assertTrue(accepted["manager_review_required"])
        self.assertFalse(accepted["roster_mutated"])

    def test_decline_closes_offer_without_roster_mutation(self):
        offer = self.create()
        declined = respond_to_offer(offer=offer, principal=self.recipient, decision="decline",
                                    expected_roster_revision=7, responded_at=self.now)
        self.assertEqual(declined["status"], "declined")
        self.assertFalse(declined["manager_review_required"])
        self.assertFalse(declined["roster_mutated"])

    def test_wrong_recipient_cross_venue_and_stale_revision_denied(self):
        offer = self.create()
        for principal in (self.owner, SimpleNamespace(authenticated=True, venue_id="fictional-b", staff_id="worker-2")):
            with self.assertRaises(PermissionError):
                respond_to_offer(offer=offer, principal=principal, decision="accept",
                                 expected_roster_revision=7, responded_at=self.now)
        with self.assertRaises(ValueError):
            respond_to_offer(offer=offer, principal=self.recipient, decision="accept",
                             expected_roster_revision=8, responded_at=self.now)

    def test_no_double_response_and_invalid_decision(self):
        offer = self.create()
        accepted = respond_to_offer(offer=offer, principal=self.recipient, decision="accept",
                                    expected_roster_revision=7, responded_at=self.now)
        with self.assertRaises(ValueError):
            respond_to_offer(offer=accepted, principal=self.recipient, decision="decline",
                             expected_roster_revision=7, responded_at=self.now)
        with self.assertRaises(ValueError):
            respond_to_offer(offer=offer, principal=self.recipient, decision="maybe",
                             expected_roster_revision=7, responded_at=self.now)

    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            self.create(created_at=datetime(2026, 12, 21, 12))
        offer = self.create()
        with self.assertRaises(ValueError):
            respond_to_offer(offer=offer, principal=self.recipient, decision="accept",
                             expected_roster_revision=7, responded_at=datetime(2026, 12, 21, 12))

    def test_offering_employee_can_withdraw_before_recipient_response(self):
        from employee_shift_swap_offer import withdraw_offer
        offer = self.create()
        withdrawn = withdraw_offer(offer=offer, principal=self.owner, withdrawn_at=self.now)
        self.assertEqual(withdrawn["status"], "withdrawn")
        self.assertEqual(withdrawn["withdrawn_by_actor_id"], "employee-1")
        self.assertFalse(withdrawn["roster_mutated"])
        self.assertFalse(withdrawn["notifications_sent"])
        self.assertEqual(offer["status"], "pending_recipient")

    def test_offering_employee_can_withdraw_after_acceptance_before_manager_decision(self):
        from employee_shift_swap_offer import withdraw_offer
        accepted = respond_to_offer(offer=self.create(), principal=self.recipient, decision="accept",
                                    expected_roster_revision=7, responded_at=self.now)
        withdrawn = withdraw_offer(offer=accepted, principal=self.owner, withdrawn_at=self.now)
        self.assertEqual(withdrawn["status"], "withdrawn")
        self.assertFalse(withdrawn["manager_review_required"])

    def test_only_sender_same_venue_and_authenticated_actor_can_withdraw(self):
        from employee_shift_swap_offer import withdraw_offer
        offer = self.create()
        principals = (
            self.recipient,
            SimpleNamespace(authenticated=True, venue_id="fictional-b", staff_id="worker-1", actor_id="employee-1"),
            SimpleNamespace(authenticated=False, venue_id="fictional-a", staff_id="worker-1", actor_id="employee-1"),
            SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id="worker-1"),
        )
        for principal in principals:
            with self.assertRaises(PermissionError):
                withdraw_offer(offer=offer, principal=principal, withdrawn_at=self.now)

    def test_terminal_offer_and_backdated_or_naive_withdrawal_rejected(self):
        from employee_shift_swap_offer import withdraw_offer
        declined = respond_to_offer(offer=self.create(), principal=self.recipient, decision="decline",
                                    expected_roster_revision=7, responded_at=self.now)
        with self.assertRaises(ValueError):
            withdraw_offer(offer=declined, principal=self.owner, withdrawn_at=self.now)
        with self.assertRaises(ValueError):
            withdraw_offer(offer=self.create(), principal=self.owner,
                           withdrawn_at=datetime(2026, 12, 21, 11))
        with self.assertRaises(ValueError):
            withdraw_offer(offer=self.create(), principal=self.owner,
                           withdrawn_at=datetime(2026, 12, 21, 11, tzinfo=timezone.utc))

    def test_manager_approval_is_authorized_and_does_not_mutate_roster(self):
        accepted = respond_to_offer(offer=self.create(), principal=self.recipient, decision="accept",
                                    expected_roster_revision=7, responded_at=self.now)
        manager = SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id="manager-1",
            actor_id="manager-1", role="manager", capabilities=frozenset({"staff.shift_swap.review"}))
        reviewed = review_offer(offer=accepted, principal=manager, decision="approve",
                                expected_roster_revision=7, reviewed_at=self.now)
        self.assertEqual(reviewed["status"], "manager_approved_pending_roster_change")
        self.assertEqual(reviewed["manager_actor_id"], "manager-1")
        self.assertFalse(reviewed["roster_mutated"])
        self.assertFalse(reviewed["notifications_sent"])

    def test_manager_rejection_closes_offer_without_roster_mutation(self):
        accepted = respond_to_offer(offer=self.create(), principal=self.recipient, decision="accept",
                                    expected_roster_revision=7, responded_at=self.now)
        manager = SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id="manager-1",
            actor_id="manager-1", role="manager", capabilities=frozenset({"staff.shift_swap.review"}))
        reviewed = review_offer(offer=accepted, principal=manager, decision="reject",
                                expected_roster_revision=7, reviewed_at=self.now)
        self.assertEqual(reviewed["status"], "manager_rejected")
        self.assertFalse(reviewed["roster_mutated"])

    def test_swap_participants_cannot_review_and_missing_capability_is_denied(self):
        accepted = respond_to_offer(offer=self.create(), principal=self.recipient, decision="accept",
                                    expected_roster_revision=7, responded_at=self.now)
        for staff_id, capabilities in (("worker-1", {"staff.shift_swap.review"}),
                                        ("worker-2", {"staff.shift_swap.review"}), ("manager-1", set())):
            manager = SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id=staff_id,
                actor_id=staff_id, role="manager", capabilities=frozenset(capabilities))
            with self.assertRaises(PermissionError):
                review_offer(offer=accepted, principal=manager, decision="approve",
                             expected_roster_revision=7, reviewed_at=self.now)

    def test_stale_revision_invalid_decision_and_repeat_review_fail(self):
        accepted = respond_to_offer(offer=self.create(), principal=self.recipient, decision="accept",
                                    expected_roster_revision=7, responded_at=self.now)
        manager = SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id="manager-1",
            actor_id="manager-1", role="manager", capabilities=frozenset({"staff.shift_swap.review"}))
        with self.assertRaises(ValueError):
            review_offer(offer=accepted, principal=manager, decision="approve",
                         expected_roster_revision=8, reviewed_at=self.now)
        with self.assertRaises(ValueError):
            review_offer(offer=accepted, principal=manager, decision="maybe",
                         expected_roster_revision=7, reviewed_at=self.now)
        reviewed = review_offer(offer=accepted, principal=manager, decision="approve",
                                expected_roster_revision=7, reviewed_at=self.now)
        with self.assertRaises(ValueError):
            review_offer(offer=reviewed, principal=manager, decision="reject",
                         expected_roster_revision=7, reviewed_at=self.now)


class RecipientShiftSwapRetractionTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)
        self.owner = SimpleNamespace(authenticated=True, venue_id="fictional-a",
            staff_id="worker-1", actor_id="employee-1")
        self.recipient = SimpleNamespace(authenticated=True, venue_id="fictional-a",
            staff_id="worker-2", actor_id="employee-2")
        self.publication = {"venue_id":"fictional-a","status":"published","revision":7}
        self.shift = {"id":"shift-1","venue_id":"fictional-a","staff_id":"worker-1"}

    def accepted_offer(self):
        offer = create_offer(principal=self.owner, publication=self.publication, shift=self.shift,
            recipient_staff_id="worker-2", expected_revision=7, offer_id="offer-1", created_at=self.now)
        return respond_to_offer(offer=offer, principal=self.recipient, decision="accept",
                                expected_roster_revision=7, responded_at=self.now)

    def test_recipient_can_retract_acceptance_and_preserve_history(self):
        from employee_shift_swap_offer import retract_recipient_acceptance
        accepted = self.accepted_offer()
        result = retract_recipient_acceptance(offer=accepted, principal=self.recipient,
            expected_roster_revision=7, retracted_at=self.now)
        self.assertEqual(result["status"], "recipient_retracted")
        self.assertEqual(result["recipient_retraction"]["actor_id"], "employee-2")
        self.assertEqual(result["responded_at_utc"], accepted["responded_at_utc"])
        self.assertFalse(result["manager_review_required"])
        self.assertFalse(result["roster_mutated"])
        self.assertFalse(result["notifications_sent"])
        self.assertEqual(accepted["status"], "pending_manager")

    def test_only_authenticated_named_same_venue_recipient_can_retract(self):
        from employee_shift_swap_offer import retract_recipient_acceptance
        accepted = self.accepted_offer()
        denied = (self.owner,
            SimpleNamespace(authenticated=True, venue_id="fictional-b", staff_id="worker-2", actor_id="employee-2"),
            SimpleNamespace(authenticated=False, venue_id="fictional-a", staff_id="worker-2", actor_id="employee-2"))
        for principal in denied:
            with self.assertRaises(PermissionError):
                retract_recipient_acceptance(offer=accepted, principal=principal,
                    expected_roster_revision=7, retracted_at=self.now)

    def test_only_pending_manager_state_and_exact_integer_revision_allowed(self):
        from employee_shift_swap_offer import retract_recipient_acceptance
        pending = create_offer(principal=self.owner, publication=self.publication, shift=self.shift,
            recipient_staff_id="worker-2", expected_revision=7, offer_id="offer-1", created_at=self.now)
        with self.assertRaises(ValueError):
            retract_recipient_acceptance(offer=pending, principal=self.recipient,
                expected_roster_revision=7, retracted_at=self.now)
        accepted = self.accepted_offer()
        for revision in (8, True):
            with self.assertRaises(ValueError):
                retract_recipient_acceptance(offer=accepted, principal=self.recipient,
                    expected_roster_revision=revision, retracted_at=self.now)

    def test_acceptance_provenance_and_retraction_time_are_validated(self):
        from employee_shift_swap_offer import retract_recipient_acceptance
        accepted = self.accepted_offer()
        for value in (None, "not-a-date", "2026-12-27T12:00:00"):
            malformed = {**accepted, "responded_at_utc": value}
            with self.assertRaises(ValueError):
                retract_recipient_acceptance(offer=malformed, principal=self.recipient,
                    expected_roster_revision=7, retracted_at=self.now)
        with self.assertRaises(ValueError):
            retract_recipient_acceptance(offer=accepted, principal=self.recipient,
                expected_roster_revision=7, retracted_at=datetime(2026, 12, 27, 11, tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            retract_recipient_acceptance(offer=accepted, principal=self.recipient,
                expected_roster_revision=7, retracted_at=datetime(2026, 12, 27, 12))

    def test_actor_provenance_and_terminal_repeat_are_rejected(self):
        from employee_shift_swap_offer import retract_recipient_acceptance
        accepted = self.accepted_offer()
        missing_actor = SimpleNamespace(authenticated=True, venue_id="fictional-a", staff_id="worker-2")
        with self.assertRaises(PermissionError):
            retract_recipient_acceptance(offer=accepted, principal=missing_actor,
                expected_roster_revision=7, retracted_at=self.now)
        result = retract_recipient_acceptance(offer=accepted, principal=self.recipient,
            expected_roster_revision=7, retracted_at=self.now)
        with self.assertRaises(ValueError):
            retract_recipient_acceptance(offer=result, principal=self.recipient,
                expected_roster_revision=7, retracted_at=self.now)


    def test_manager_cannot_review_after_recipient_retracts_acceptance(self):
        from employee_shift_swap_offer import retract_recipient_acceptance
        accepted = self.accepted_offer()
        retracted = retract_recipient_acceptance(offer=accepted, principal=self.recipient,
            expected_roster_revision=7, retracted_at=self.now)
        manager = SimpleNamespace(authenticated=True, venue_id="fictional-a",
            staff_id="manager-1", actor_id="manager-1", role="manager",
            capabilities=frozenset({"staff.shift_swap.review"}))
        with self.assertRaises(ValueError):
            review_offer(offer=retracted, principal=manager, decision="approve",
                expected_roster_revision=7, reviewed_at=self.now)
        with self.assertRaises(ValueError):
            review_offer(offer=retracted, principal=manager, decision="reject",
                expected_roster_revision=7, reviewed_at=self.now)
        self.assertEqual(retracted["status"], "recipient_retracted")
        self.assertFalse(retracted["roster_mutated"])
        self.assertFalse(retracted["notifications_sent"])


if __name__ == "__main__":
    unittest.main()
