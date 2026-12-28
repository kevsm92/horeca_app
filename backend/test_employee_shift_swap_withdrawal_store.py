import json
import sqlite3
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from employee_shift_swap_store import initialize as initialize_offer_store, create_offer, read_offer
from employee_shift_swap_withdrawal_store import initialize, withdraw_sender_offer
from employee_shift_swap_offer import respond_to_offer

NOW = datetime(2026, 12, 28, 2, tzinfo=timezone.utc)


class ShiftSwapSenderWithdrawalStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        initialize_offer_store(self.db)
        initialize(self.db)
        self.sender = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a"
        )
        self.recipient = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="staff-b", actor_id="actor-b"
        )
        self.offer = {
            "id": "offer-1", "venue_id": "venue-a", "shift_id": "shift-1",
            "offered_by_staff_id": "staff-a", "recipient_staff_id": "staff-b",
            "roster_revision": 9, "status": "pending_recipient",
            "created_at_utc": "2026-12-27T20:00:00+00:00",
            "manager_review_required": True, "roster_mutated": False,
            "notifications_sent": False,
        }
        create_offer(self.db, offer=self.offer, event_id="event-created")

    def tearDown(self):
        self.db.close()

    def withdraw(self, **overrides):
        args = dict(principal=self.sender, offer_id="offer-1",
                    expected_roster_revision=9, withdrawn_at=NOW, event_id="withdraw-1")
        args.update(overrides)
        return withdraw_sender_offer(self.db, **args)

    def test_sender_withdrawal_is_atomic_and_auditable(self):
        result = self.withdraw()
        stored = read_offer(self.db, principal=self.sender, offer_id="offer-1")
        event = self.db.execute(
            "SELECT actor_id, withdrawn_at, payload FROM shift_swap_sender_withdrawals"
        ).fetchone()
        self.assertEqual(stored["status"], "withdrawn")
        self.assertEqual(stored["withdrawn_by_actor_id"], "actor-a")
        self.assertEqual(result["withdrawn_at_utc"], NOW.isoformat())
        self.assertEqual(event[0], "actor-a")
        self.assertEqual(json.loads(event[2])["event_id"], "withdraw-1")
        self.assertFalse(stored["roster_mutated"])
        self.assertFalse(stored["notifications_sent"])

    def test_sender_can_withdraw_after_recipient_acceptance_before_manager_review(self):
        accepted = respond_to_offer(
            offer=self.offer, principal=self.recipient, decision="accept",
            expected_roster_revision=9, responded_at=NOW,
        )
        self.db.execute(
            "UPDATE shift_swap_offers SET status=?, payload=? WHERE venue_id=? AND offer_id=?",
            ("pending_manager", json.dumps(accepted), "venue-a", "offer-1"),
        )
        result = self.withdraw()
        self.assertEqual(result["status"], "withdrawn")
        self.assertEqual(result["recipient_decision"], "accept")
        self.assertFalse(result["manager_review_required"])

    def test_only_sender_and_authenticated_same_venue_employee_may_withdraw(self):
        principals = (
            self.recipient,
            SimpleNamespace(authenticated=True, venue_id="venue-b", staff_id="staff-a", actor_id="actor-a"),
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a"),
        )
        for principal in principals:
            with self.assertRaises(PermissionError):
                self.withdraw(principal=principal)
        self.assertEqual(read_offer(self.db, principal=self.sender, offer_id="offer-1")["status"],
                         "pending_recipient")

    def test_stale_revision_terminal_state_and_duplicate_event_are_rejected(self):
        with self.assertRaises(ValueError):
            self.withdraw(expected_roster_revision=8)
        self.withdraw()
        with self.assertRaises(ValueError):
            self.withdraw(event_id="withdraw-2")
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM shift_swap_sender_withdrawals"
        ).fetchone()[0], 1)

    def test_event_id_collision_rolls_back_offer_projection(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.withdraw(event_id="event-created")
        self.assertEqual(read_offer(self.db, principal=self.sender, offer_id="offer-1")["status"],
                         "pending_recipient")
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM shift_swap_sender_withdrawals"
        ).fetchone()[0], 0)

    def test_withdrawal_ledger_is_append_only(self):
        self.withdraw()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE shift_swap_sender_withdrawals SET actor_id='tampered'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM shift_swap_sender_withdrawals")


if __name__ == "__main__":
    unittest.main()
