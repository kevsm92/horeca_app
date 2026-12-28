import json
import sqlite3
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from employee_shift_swap_manager_review_store import initialize, review_manager_offer

ACCEPTED = datetime(2026, 12, 27, 20, tzinfo=timezone.utc)
REVIEWED = datetime(2026, 12, 28, 2, tzinfo=timezone.utc)


class ManagerReviewStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""CREATE TABLE shift_swap_offers (
            venue_id TEXT, offer_id TEXT, status TEXT, roster_revision INTEGER,
            payload TEXT, PRIMARY KEY(venue_id, offer_id))""")
        initialize(self.db)
        self.manager = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="manager-1",
            actor_id="actor-m", role="manager",
            capabilities={"staff.shift_swap.review"})
        self.offer = {
            "id": "offer-1", "venue_id": "venue-a",
            "offered_by_staff_id": "staff-a", "recipient_staff_id": "staff-b",
            "roster_revision": 9, "status": "pending_manager",
            "recipient_decision": "accept", "responded_at_utc": ACCEPTED.isoformat(),
            "manager_review_required": True, "roster_mutated": False,
            "notifications_sent": False}
        self.db.execute("INSERT INTO shift_swap_offers VALUES (?, ?, ?, ?, ?)",
                        ("venue-a", "offer-1", "pending_manager", 9,
                         json.dumps(self.offer)))
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def review(self, **overrides):
        args = dict(principal=self.manager, offer_id="offer-1", decision="approve",
                    expected_roster_revision=9, reviewed_at=REVIEWED, event_id="review-1")
        args.update(overrides)
        return review_manager_offer(self.db, **args)

    def test_approval_is_atomic_and_does_not_mutate_roster_or_notify(self):
        result = self.review()
        row = self.db.execute("SELECT status, payload FROM shift_swap_offers").fetchone()
        event = self.db.execute(
            "SELECT actor_id, decision FROM shift_swap_manager_reviews").fetchone()
        self.assertEqual(row[0], "manager_approved_pending_roster_change")
        self.assertEqual(json.loads(row[1])["manager_actor_id"], "actor-m")
        self.assertEqual(event, ("actor-m", "approve"))
        self.assertFalse(result["roster_mutated"])
        self.assertFalse(result["notifications_sent"])

    def test_rejection_is_persisted_without_roster_side_effects(self):
        result = self.review(decision="reject")
        self.assertEqual(result["status"], "manager_rejected")
        self.assertFalse(result["roster_mutated"])

    def test_participant_cannot_review_own_offer(self):
        for staff in ("staff-a", "staff-b"):
            principal = SimpleNamespace(**{**vars(self.manager), "staff_id": staff})
            with self.assertRaises(PermissionError):
                self.review(principal=principal)
        self.assertEqual(self.db.execute(
            "SELECT status FROM shift_swap_offers").fetchone()[0], "pending_manager")

    def test_role_capability_and_authentication_are_required(self):
        bad = [
            SimpleNamespace(**{**vars(self.manager), "role": "employee"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": set()}),
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
        ]
        for principal in bad:
            with self.assertRaises(PermissionError):
                self.review(principal=principal)
        with self.assertRaises(LookupError):
            self.review(principal=SimpleNamespace(
                **{**vars(self.manager), "venue_id": "venue-b"}))

    def test_stale_revision_terminal_offer_and_duplicate_review_are_rejected(self):
        with self.assertRaises(ValueError):
            self.review(expected_roster_revision=8)
        self.review()
        with self.assertRaises(ValueError):
            self.review(event_id="review-2")
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM shift_swap_manager_reviews").fetchone()[0], 1)

    def test_duplicate_event_id_rolls_back_projection(self):
        self.db.execute("INSERT INTO shift_swap_offers VALUES ('venue-b','other',"
                        "'pending_manager',9,'{}')")
        self.db.execute("INSERT INTO shift_swap_manager_reviews VALUES "
                        "('review-1','venue-b','other','actor-x','reject',?,'{}')",
                        (REVIEWED.isoformat(),))
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.review()
        self.assertEqual(self.db.execute(
            "SELECT status FROM shift_swap_offers").fetchone()[0], "pending_manager")

    def test_review_ledger_is_append_only(self):
        self.review()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE shift_swap_manager_reviews SET decision='reject'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM shift_swap_manager_reviews")

    def test_rejects_review_before_acceptance_and_naive_time(self):
        with self.assertRaises(ValueError):
            self.review(reviewed_at=datetime(2026, 12, 26, 2, tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            self.review(reviewed_at=datetime(2026, 12, 28, 2))


if __name__ == "__main__":
    unittest.main()
