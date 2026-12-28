import json
import sqlite3
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from backend.employee_shift_swap_apply_store import apply_approved_offer, initialize as initialize_apply
from backend.employee_shift_swap_manager_review_store import initialize as initialize_review, review_manager_offer
from backend.employee_shift_swap_store import initialize as initialize_offers
from backend.roster_revision_store import initialize as initialize_rosters


class ApprovedOfferApplyTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        initialize_offers(self.db)
        initialize_review(self.db)
        initialize_rosters(self.db)
        initialize_apply(self.db)
        self.manager = SimpleNamespace(
            authenticated=True, venue_id="v1", staff_id="manager-1",
            actor_id="actor-1", role="manager",
            capabilities={"staff.shift_swap.review"},
        )
        self.now = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
        shifts = [
            {"id": "shift-1", "venue_id": "v1", "staff_id": "s1",
             "start_utc": "2026-12-28T15:00:00+00:00",
             "end_utc": "2026-12-28T20:00:00+00:00", "station": "floor"},
            {"id": "shift-2", "venue_id": "v1", "staff_id": "s2",
             "start_utc": "2026-12-28T10:00:00+00:00",
             "end_utc": "2026-12-28T14:00:00+00:00", "station": "bar"},
        ]
        snapshot = {"venue_id": "v1", "status": "published", "shifts": shifts}
        self.db.execute(
            "INSERT INTO roster_snapshots VALUES (?, ?, ?, ?)",
            ("v1", "2026-12-28", 4, json.dumps(snapshot)),
        )
        offer = {
            "id": "offer-1", "venue_id": "v1", "shift_id": "shift-1",
            "offered_by_staff_id": "s1", "recipient_staff_id": "s2",
            "roster_revision": 4, "status": "pending_manager",
            "recipient_decision": "accept",
            "responded_at_utc": "2026-12-28T11:00:00+00:00",
            "manager_review_required": True, "roster_mutated": False,
        }
        self.db.execute(
            "INSERT INTO shift_swap_offers VALUES (?, ?, ?, ?, ?)",
            ("v1", "offer-1", "pending_manager", 4, json.dumps(offer)),
        )
        self.db.commit()
        review_manager_offer(
            self.db, principal=self.manager, offer_id="offer-1",
            decision="approve", expected_roster_revision=4,
            reviewed_at=self.now, event_id="review-1",
        )

    def tearDown(self):
        self.db.close()

    def apply(self, **overrides):
        args = dict(
            principal=self.manager, offer_id="offer-1",
            week_start="2026-12-28", expected_roster_revision=4,
            applied_at=datetime(2026, 12, 28, 13, tzinfo=timezone.utc),
            event_id="apply-1",
        )
        args.update(overrides)
        return apply_approved_offer(self.db, **args)

    def test_transfer_and_revision_commit_atomically(self):
        result = self.apply()
        revision, raw = self.db.execute(
            "SELECT revision, payload FROM roster_snapshots"
        ).fetchone()
        self.assertEqual(revision, 5)
        self.assertEqual(
            next(s for s in json.loads(raw)["shifts"] if s["id"] == "shift-1")["staff_id"],
            "s2",
        )
        self.assertEqual(result["status"], "roster_changed")
        self.assertTrue(result["roster_mutated"])
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM shift_swap_roster_changes").fetchone()[0],
            1,
        )

    def test_overlap_rolls_back_snapshot_offer_and_ledger(self):
        raw = self.db.execute("SELECT payload FROM roster_snapshots").fetchone()[0]
        snapshot = json.loads(raw)
        snapshot["shifts"].append({
            "id": "shift-3", "venue_id": "v1", "staff_id": "s2",
            "start_utc": "2026-12-28T18:00:00+00:00",
            "end_utc": "2026-12-28T22:00:00+00:00",
        })
        self.db.execute(
            "UPDATE roster_snapshots SET payload=?", (json.dumps(snapshot),)
        )
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.apply()
        self.assertEqual(
            self.db.execute("SELECT revision FROM roster_snapshots").fetchone()[0], 4
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM shift_swap_offers").fetchone()[0],
            "manager_approved_pending_roster_change",
        )
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM shift_swap_roster_changes").fetchone()[0],
            0,
        )

    def test_stale_revision_and_participant_actor_rejected(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            self.apply(expected_roster_revision=3)
        participant = SimpleNamespace(**{**vars(self.manager), "staff_id": "s1"})
        with self.assertRaises(PermissionError):
            self.apply(principal=participant)

    def test_reapplication_is_rejected(self):
        self.apply()
        with self.assertRaisesRegex(ValueError, "not approved"):
            self.apply(event_id="apply-2", expected_roster_revision=5)

    def test_append_only_event_ledger(self):
        self.apply()
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.execute("DELETE FROM shift_swap_roster_changes")


if __name__ == "__main__":
    unittest.main()
