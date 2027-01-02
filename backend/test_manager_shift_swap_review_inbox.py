import json
import sqlite3
import unittest
from types import SimpleNamespace
from manager_shift_swap_review_inbox import manager_shift_swap_review_inbox


class ManagerShiftSwapReviewInboxTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("""CREATE TABLE shift_swap_offers (
            venue_id TEXT, offer_id TEXT, status TEXT, roster_revision INTEGER,
            payload TEXT, PRIMARY KEY(venue_id, offer_id))""")
        self.manager = SimpleNamespace(
            authenticated=True, role="manager", venue_id="venue-a", staff_id="manager-1",
            capabilities={"staff.shift_swap.review"})
        self._insert("offer-b", "venue-a", "pending_manager", 7, "staff-a", "staff-b", "2026-12-28T02:00:00Z")
        self._insert("offer-a", "venue-a", "pending_manager", 8, "staff-c", "staff-d", "2026-12-28T01:00:00+00:00")
        self._insert("foreign", "venue-b", "pending_manager", 9, "staff-e", "staff-f", "2026-12-28T00:00:00Z")
        self._insert("terminal", "venue-a", "manager_rejected", 7, "staff-g", "staff-h", "2026-12-28T00:00:00Z", required=False)

    def tearDown(self):
        self.db.close()

    def _insert(self, offer_id, venue, status, revision, sender, recipient, accepted, required=True):
        offer = {"id": offer_id, "venue_id": venue, "shift_id": "shift-" + offer_id,
                 "offered_by_staff_id": sender, "recipient_staff_id": recipient,
                 "roster_revision": revision, "status": status,
                 "recipient_decision": "accept", "responded_at_utc": accepted,
                 "manager_review_required": required}
        self.db.execute("INSERT INTO shift_swap_offers VALUES (?, ?, ?, ?, ?)",
                        (venue, offer_id, status, revision, json.dumps(offer)))
        self.db.commit()

    def read(self, **overrides):
        args = {"principal": self.manager, "db": self.db}
        args.update(overrides)
        return manager_shift_swap_review_inbox(**args)

    def test_reads_only_same_venue_pending_manager_offers_in_stable_order(self):
        result = self.read()
        self.assertEqual([x["offer_id"] for x in result["offers"]], ["offer-a", "offer-b"])
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["data_scope"], "same_venue_shift_swap_review_queue")

    def test_marks_offer_not_reviewable_when_manager_is_a_participant(self):
        self._insert("own", "venue-a", "pending_manager", 9, "manager-1", "staff-x", "2026-12-28T03:00:00Z")
        result = self.read()
        own = next(x for x in result["offers"] if x["offer_id"] == "own")
        self.assertFalse(own["reviewable_by_current_manager"])

    def test_requires_authentication_role_capability_and_trusted_identity(self):
        invalid = [
            SimpleNamespace(**{**vars(self.manager), "authenticated": False}),
            SimpleNamespace(**{**vars(self.manager), "role": "employee"}),
            SimpleNamespace(**{**vars(self.manager), "capabilities": set()}),
            SimpleNamespace(**{**vars(self.manager), "venue_id": ""}),
            SimpleNamespace(**{**vars(self.manager), "staff_id": None}),
        ]
        for principal in invalid:
            with self.assertRaises(PermissionError):
                self.read(principal=principal)

    def test_limit_is_bounded_and_boolean_is_not_integer(self):
        for limit in (True, 0, 101):
            with self.assertRaises(ValueError):
                self.read(limit=limit)
        self.assertTrue(self.read(limit=1)["truncated"])

    def test_malformed_or_inconsistent_pending_projection_fails_closed(self):
        self.db.execute("UPDATE shift_swap_offers SET payload='{}' WHERE offer_id='offer-a'")
        self.db.commit()
        with self.assertRaises(ValueError):
            self.read()

    def test_naive_acceptance_timestamp_fails_closed(self):
        self._insert("bad-time", "venue-a", "pending_manager", 9, "staff-i", "staff-j", "2026-12-28T03:00:00")
        with self.assertRaises(ValueError):
            self.read()

    def test_projection_does_not_mutate_offer_rows_or_expose_unnecessary_fields(self):
        before = self.db.execute("SELECT offer_id,status,payload FROM shift_swap_offers ORDER BY offer_id").fetchall()
        result = self.read()
        after = self.db.execute("SELECT offer_id,status,payload FROM shift_swap_offers ORDER BY offer_id").fetchall()
        self.assertEqual(before, after)
        rendered = str(result)
        self.assertNotIn("venue-b", rendered)
        self.assertNotIn("contact", rendered)
        self.assertNotIn("pay", rendered)
        self.assertFalse(result["roster_mutated"])
        self.assertFalse(result["notifications_sent"])


if __name__ == "__main__":
    unittest.main()
