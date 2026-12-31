import json
import sqlite3
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from break_correction_decisions import init_decision_schema, decide_break_correction


class BreakCorrectionDecisionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""CREATE TABLE break_correction_requests (
            venue_id TEXT NOT NULL, request_id TEXT NOT NULL, employee_id TEXT NOT NULL,
            shift_id TEXT NOT NULL, event_id TEXT NOT NULL, requested_occurred_at TEXT NOT NULL,
            reason TEXT NOT NULL, submitted_at TEXT NOT NULL,
            status TEXT NOT NULL, decided_at TEXT, decided_by TEXT, decision_note TEXT,
            withdrawn_at TEXT, revision INTEGER NOT NULL,
            PRIMARY KEY (venue_id,request_id))""")
        self.now = datetime(2026, 12, 31, 4, tzinfo=timezone.utc)
        self.db.execute("""INSERT INTO break_correction_requests VALUES
            (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            "venue-a", "req-a", "staff-a", "shift-a", "attendance-a",
            (self.now-timedelta(minutes=20)).isoformat(), "Missed kiosk tap",
            (self.now-timedelta(minutes=10)).isoformat(), "PENDING", None, None,
            None, None, 1))
        self.db.commit()
        init_decision_schema(self.db)
        self.manager = SimpleNamespace(authenticated=True, role="manager",
                                       venue_id="venue-a", actor_id="manager-a")

    def tearDown(self):
        self.db.close()

    def decide(self, **kwargs):
        args = dict(principal=self.manager, request_id="req-a", expected_revision=1,
                    approve=True, note="Verified against kiosk incident log",
                    decided_at=self.now,
                    manager_can_review=lambda venue, actor: venue == "venue-a" and actor == "manager-a")
        args.update(kwargs)
        return decide_break_correction(self.db, **args)

    def test_manager_approval_is_persisted_with_append_only_provenance(self):
        result = self.decide()
        row = self.db.execute("SELECT status,decided_by,revision FROM break_correction_requests").fetchone()
        self.assertEqual(row, ("APPROVED", "manager-a", 2))
        audit = self.db.execute("SELECT action,actor_id,revision,payload FROM break_correction_decisions").fetchone()
        self.assertEqual(audit[:3], ("APPROVED", "manager-a", 2))
        self.assertFalse(json.loads(audit[3])["source_attendance_mutated"])
        self.assertEqual(result.status, "APPROVED")

    def test_rejection_is_a_terminal_review_outcome_not_a_punch_edit(self):
        self.decide(approve=False, note="Insufficient evidence")
        row = self.db.execute("SELECT status,event_id FROM break_correction_requests").fetchone()
        self.assertEqual(row, ("REJECTED", "attendance-a"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM break_correction_decisions").fetchone()[0], 1)

    def test_staff_or_unauthenticated_actor_cannot_decide(self):
        for principal in (
            SimpleNamespace(authenticated=True, role="staff", venue_id="venue-a", actor_id="staff-a"),
            SimpleNamespace(authenticated=False, role="manager", venue_id="venue-a", actor_id="manager-a"),
            SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a", actor_id="staff-a"),
        ):
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                self.decide(principal=principal)

    def test_foreign_venue_without_explicit_capability_is_denied(self):
        foreign = SimpleNamespace(authenticated=True, role="manager", venue_id="venue-b", actor_id="manager-b")
        with self.assertRaisesRegex(PermissionError, "explicit venue-scoped"):
            self.decide(principal=foreign)

    def test_stale_revision_and_second_decision_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            self.decide(expected_revision=2)
        self.decide()
        with self.assertRaisesRegex(ValueError, "already decided"):
            self.decide()

    def test_invalid_decision_fields_fail_closed(self):
        for kwargs in ({"approve": "yes"}, {"note": "  "},
                       {"decided_at": datetime(2026, 12, 31, 4)},
                       {"expected_revision": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.decide(**kwargs)

    def test_decision_ledger_cannot_be_updated_or_deleted(self):
        self.decide()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            self.db.execute("UPDATE break_correction_decisions SET note='changed'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "retained"):
            self.db.execute("DELETE FROM break_correction_decisions")

    def test_versioned_migration_enforces_constraints_and_append_only_history(self):
        db = sqlite3.connect(":memory:")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("""CREATE TABLE break_correction_requests (
            venue_id TEXT NOT NULL, request_id TEXT NOT NULL,
            PRIMARY KEY (venue_id, request_id))""")
        db.execute("INSERT INTO break_correction_requests VALUES ('venue-a','req-a')")
        migration = (Path(__file__).parent / "migrations" /
                     "2026-12-31_break_correction_decisions.sql").read_text()
        db.executescript(migration)

        valid = ("venue-a", "req-a", 2, "manager-a", "APPROVED",
                 self.now.isoformat(), "Reviewed evidence", "decision-a", "{}")
        sql = """INSERT INTO break_correction_decisions
            (venue_id,request_id,revision,actor_id,action,decided_at,note,event_id,payload)
            VALUES (?,?,?,?,?,?,?,?,?)"""
        db.execute(sql, valid)
        invalid_rows = (
            ("", "req-a", 3, "manager-a", "APPROVED", self.now.isoformat(), "ok", "e-2", "{}"),
            ("venue-a", "req-a", 1, "manager-a", "APPROVED", self.now.isoformat(), "ok", "e-3", "{}"),
            ("venue-a", "req-a", 3, "", "APPROVED", self.now.isoformat(), "ok", "e-4", "{}"),
            ("venue-a", "req-a", 3, "manager-a", "PENDING", self.now.isoformat(), "ok", "e-5", "{}"),
            ("venue-a", "req-a", 3, "manager-a", "REJECTED", self.now.isoformat(), "  ", "e-6", "{}"),
            ("venue-a", "req-a", 3, "manager-a", "REJECTED", self.now.isoformat(), "x" * 241, "e-7", "{}"),
            ("venue-a", "missing", 3, "manager-a", "REJECTED", self.now.isoformat(), "ok", "e-8", "{}"),
        )
        for row in invalid_rows:
            with self.subTest(row=row), self.assertRaises(sqlite3.IntegrityError):
                db.execute(sql, row)
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute(sql, (*valid[:7], "decision-a", "{}"))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            db.execute("UPDATE break_correction_decisions SET note='rewritten'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "retained"):
            db.execute("DELETE FROM break_correction_decisions")
        db.close()

    def test_generic_manager_role_without_explicit_capability_is_denied(self):
        with self.assertRaisesRegex(PermissionError, "explicit venue-scoped"):
            decide_break_correction(
                self.db, principal=self.manager, request_id="req-a", expected_revision=1,
                approve=True, note="Reviewed", decided_at=self.now,
                manager_can_review=lambda venue, actor: False,
            )
        status, revision = self.db.execute(
            "SELECT status,revision FROM break_correction_requests WHERE venue_id='venue-a' AND request_id='req-a'"
        ).fetchone()
        self.assertEqual((status, revision), ("PENDING", 1))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM break_correction_decisions").fetchone()[0], 0)

    def test_capability_is_checked_against_server_derived_venue_and_actor(self):
        observed = []
        self.decide(manager_can_review=lambda venue, actor: observed.append((venue, actor)) or True)
        self.assertEqual(observed, [("venue-a", "manager-a")])


if __name__ == "__main__":
    unittest.main()
