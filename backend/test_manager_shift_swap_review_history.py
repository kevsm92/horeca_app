import json
import sqlite3
import unittest
from types import SimpleNamespace

from manager_shift_swap_review_history import manager_shift_swap_review_history


class ManagerShiftSwapReviewHistoryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("""CREATE TABLE shift_swap_manager_reviews (
            event_id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, offer_id TEXT NOT NULL,
            actor_id TEXT NOT NULL, decision TEXT NOT NULL, reviewed_at TEXT NOT NULL,
            payload TEXT NOT NULL)""")
        self.manager = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="manager-1",
            role="manager", capabilities={"staff.shift_swap.review"})
        self.insert("review-1", "offer-1", "approve", "2026-12-28T08:00:00+00:00")
        self.insert("review-2", "offer-2", "reject", "2026-12-28T09:00:00+00:00")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def insert(self, event, offer, decision, reviewed_at, venue="venue-a", actor="manager-1"):
        evidence = {"event_id": event, "venue_id": venue, "offer_id": offer,
                    "actor_id": actor, "decision": decision, "reviewed_at": reviewed_at}
        self.db.execute("INSERT INTO shift_swap_manager_reviews VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (event, venue, offer, actor, decision, reviewed_at, json.dumps(evidence)))

    def test_returns_newest_minimal_same_venue_decisions(self):
        self.insert("foreign", "offer-x", "approve", "2026-12-28T10:00:00+00:00", venue="venue-b")
        result = manager_shift_swap_review_history(principal=self.manager, db=self.db)
        self.assertEqual([x["offer_id"] for x in result["reviews"]], ["offer-2", "offer-1"])
        self.assertEqual(result["reviews"][0]["decision"], "reject")
        self.assertEqual(result["data_scope"], "same_venue_shift_swap_manager_review_history")
        self.assertNotIn("venue_id", result["reviews"][0])

    def test_orders_equivalent_instants_by_time_not_timestamp_text(self):
        self.insert("review-3", "offer-3", "approve", "2026-12-28T09:00:00+02:00")
        result = manager_shift_swap_review_history(principal=self.manager, db=self.db)
        self.assertEqual([x["offer_id"] for x in result["reviews"]],
                         ["offer-2", "offer-1", "offer-3"])

    def test_limit_is_bounded_and_reports_truncation(self):
        result = manager_shift_swap_review_history(principal=self.manager, db=self.db, limit=1)
        self.assertEqual(result["count"], 1)
        self.assertTrue(result["truncated"])
        for value in (0, 101, True, 1.5):
            with self.assertRaises(ValueError):
                manager_shift_swap_review_history(principal=self.manager, db=self.db, limit=value)

    def test_authentication_role_capability_and_trusted_identity_required(self):
        bad = [
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
            SimpleNamespace(**{**vars(self.manager), "role": "employee"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": set()}),
            SimpleNamespace(**{**vars(self.manager), "venue_id": " "}),
            SimpleNamespace(**{**vars(self.manager), "staff_id": " "}),
        ]
        for principal in bad:
            with self.assertRaises(PermissionError):
                manager_shift_swap_review_history(principal=principal, db=self.db)

    def test_corrupt_or_naive_timestamp_is_not_silently_returned(self):
        self.insert("bad-time", "offer-bad", "approve", "2026-12-28T10:00:00")
        with self.assertRaises(ValueError):
            manager_shift_swap_review_history(principal=self.manager, db=self.db)

    def test_ledger_payload_must_match_columns(self):
        self.db.execute("UPDATE shift_swap_manager_reviews SET payload='{}' WHERE event_id='review-1'")
        with self.assertRaises(ValueError):
            manager_shift_swap_review_history(principal=self.manager, db=self.db)

    def test_invalid_decision_is_rejected(self):
        self.db.execute("UPDATE shift_swap_manager_reviews SET decision='maybe' WHERE event_id='review-1'")
        with self.assertRaises(ValueError):
            manager_shift_swap_review_history(principal=self.manager, db=self.db)


if __name__ == "__main__":
    unittest.main()
