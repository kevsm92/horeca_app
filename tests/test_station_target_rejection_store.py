import sqlite3
import unittest
from dataclasses import dataclass
from datetime import datetime, timezone

from horeca_ops.station_target_rejection_store import init_schema, reject_revision


@dataclass(frozen=True)
class Principal:
    authenticated: bool = True
    role: str = "manager"
    venue_id: str = "venue-a"
    staff_id: str = "manager-a"


class StationTargetRejectionStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        init_schema(self.db)
        self.db.execute("INSERT INTO station_target_revisions VALUES ('venue-a','weekly',1)")
        self.db.commit()
        self.now = datetime(2026, 12, 31, 2, tzinfo=timezone.utc)

    def tearDown(self):
        self.db.close()

    def reject(self, **overrides):
        args = dict(principal=Principal(staff_id="manager-b"), target_set_id="weekly",
                    revision=1, expected_revision=1, rejected_at=self.now,
                    reason="coverage assumptions need revision")
        args.update(overrides)
        return reject_revision(self.db, **args)

    def test_persists_rejection_and_audit_atomically(self):
        result = self.reject()
        self.assertEqual(result["rejected_by"], "manager-b")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM station_target_rejections").fetchone()[0], 1)
        event = self.db.execute("SELECT action,actor_id,reason FROM station_target_audit").fetchone()
        self.assertEqual(event, ("rejected", "manager-b", "coverage assumptions need revision"))

    def test_duplicate_rejection_is_rejected_without_second_audit_event(self):
        self.reject()
        with self.assertRaises(sqlite3.IntegrityError):
            self.reject(principal=Principal(staff_id="manager-c"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM station_target_audit").fetchone()[0], 1)

    def test_approved_revision_cannot_be_rejected(self):
        self.db.execute("INSERT INTO station_target_approvals VALUES ('venue-a','weekly',1)")
        self.db.commit()
        with self.assertRaisesRegex(RuntimeError, "approved"):
            self.reject()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM station_target_rejections").fetchone()[0], 0)

    def test_wrong_venue_and_non_manager_are_denied(self):
        with self.assertRaises(LookupError):
            self.reject(principal=Principal(venue_id="venue-b"))
        with self.assertRaises(PermissionError):
            self.reject(principal=Principal(role="employee"))

    def test_stale_revision_and_invalid_reason_are_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "stale"):
            self.reject(expected_revision=2)
        with self.assertRaisesRegex(ValueError, "reason"):
            self.reject(reason="  ")

    def test_rejection_and_audit_rows_are_immutable(self):
        self.reject()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
            self.db.execute("UPDATE station_target_rejections SET reason='rewritten' WHERE revision=1")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            self.db.execute("DELETE FROM station_target_audit WHERE revision=1")

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            self.reject(rejected_at=datetime(2026, 12, 31, 2))


if __name__ == "__main__":
    unittest.main()
