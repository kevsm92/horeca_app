import json
import sqlite3
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from employee_shift_swap_offer import respond_to_offer
from employee_shift_swap_store import initialize, create_offer, read_offer, retract_recipient_acceptance

NOW = datetime(2026, 12, 28, 1, tzinfo=timezone.utc)

class ShiftSwapStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        initialize(self.db)
        self.sender = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a")
        self.recipient = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-b", actor_id="actor-b")
        self.offer = {
            "id":"offer-1", "venue_id":"venue-a", "shift_id":"shift-1",
            "offered_by_staff_id":"staff-a", "recipient_staff_id":"staff-b",
            "roster_revision":9, "status":"pending_recipient",
            "created_at_utc":"2026-12-27T20:00:00+00:00",
            "manager_review_required":True, "roster_mutated":False, "notifications_sent":False,
        }
        create_offer(self.db, offer=self.offer, event_id="event-created")
        self.accepted = respond_to_offer(
            offer=self.offer, principal=self.recipient, decision="accept",
            expected_roster_revision=9, responded_at=NOW,
        )
        self.db.execute(
            "UPDATE shift_swap_offers SET status=?, payload=? WHERE venue_id=? AND offer_id=?",
            ("pending_manager", json.dumps(self.accepted), "venue-a", "offer-1"),
        )

    def tearDown(self):
        self.db.close()

    def retract(self, **kw):
        args = dict(principal=self.recipient, offer_id="offer-1",
                    expected_roster_revision=9, retracted_at=NOW, event_id="event-retract")
        args.update(kw)
        return retract_recipient_acceptance(self.db, **args)

    def test_recipient_retraction_is_persisted_with_original_acceptance(self):
        result = self.retract()
        stored = read_offer(self.db, principal=self.recipient, offer_id="offer-1")
        self.assertEqual(stored["status"], "recipient_retracted")
        self.assertEqual(stored["recipient_decision"], "accept")
        self.assertEqual(stored["responded_at_utc"], NOW.isoformat())
        self.assertEqual(result["recipient_retraction"]["actor_id"], "actor-b")
        self.assertFalse(stored["roster_mutated"])
        self.assertFalse(stored["notifications_sent"])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM shift_swap_events").fetchone()[0], 2)

    def test_only_recipient_and_same_venue_can_retract(self):
        for principal in (
            self.sender,
            SimpleNamespace(authenticated=True, venue_id="venue-b", staff_id="staff-b", actor_id="actor-b"),
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-b", actor_id="actor-b"),
        ):
            with self.assertRaises(PermissionError):
                self.retract(principal=principal)
        self.assertEqual(read_offer(self.db, principal=self.recipient, offer_id="offer-1")["status"], "pending_manager")

    def test_stale_revision_and_non_pending_status_rejected_without_event(self):
        with self.assertRaises(ValueError):
            self.retract(expected_roster_revision=8)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM shift_swap_events").fetchone()[0], 1)
        self.retract()
        with self.assertRaises(ValueError):
            self.retract(event_id="event-retract-2")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM shift_swap_events").fetchone()[0], 2)

    def test_event_id_replay_rolls_back_state_change(self):
        self.retract(event_id="event-created")
        self.assertEqual(read_offer(self.db, principal=self.recipient, offer_id="offer-1")["status"], "pending_manager")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM shift_swap_events").fetchone()[0], 1)

    def test_event_ledger_rejects_update_and_delete(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE shift_swap_events SET actor_id='tampered' WHERE event_id='event-created'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM shift_swap_events WHERE event_id='event-created'")

    def test_cross_venue_and_unrelated_employee_cannot_read(self):
        for principal in (
            SimpleNamespace(authenticated=True, venue_id="venue-b", staff_id="staff-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-x"),
        ):
            with self.assertRaises((LookupError, PermissionError)):
                read_offer(self.db, principal=principal, offer_id="offer-1")

    def test_timestamp_and_actor_provenance_are_required(self):
        with self.assertRaises(ValueError):
            self.retract(retracted_at=datetime(2026, 12, 28, 1))
        bad = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-b", actor_id=" ")
        with self.assertRaises(PermissionError):
            self.retract(principal=bad)

if __name__ == "__main__":
    unittest.main()
