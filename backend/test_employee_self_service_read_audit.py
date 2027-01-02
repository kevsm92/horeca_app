import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from employee_self_service_read_audit import (
    EmployeeSelfServiceReadAudit, SelfServiceAuditConflict,
)


class EmployeeSelfServiceReadAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "audit.sqlite"
        migration = Path(__file__).parent / "migrations" / "2027-01-02_employee_self_service_read_audit.sql"
        with sqlite3.connect(self.db) as conn:
            conn.executescript(migration.read_text())
        self.store = EmployeeSelfServiceReadAudit(self.db)
        self.principal = SimpleNamespace(
            authenticated=True, membership_active=True, venue_id="venue-a", staff_id="staff-a"
        )
        self.now = datetime(2027, 1, 2, 12, 30, tzinfo=timezone(timedelta(hours=1)))

    def tearDown(self):
        self.temp.cleanup()

    def record(self, **overrides):
        values = dict(principal=self.principal, subject_staff_id="staff-a",
                      request_id="request-1", policy_version="self-read-v1",
                      occurred_at=self.now)
        values.update(overrides)
        return self.store.record_success(**values)

    def test_records_allowlisted_self_read_with_server_scope_and_utc_time(self):
        event = self.record()
        self.assertEqual(event["venue_id"], "venue-a")
        self.assertEqual(event["actor_staff_id"], "staff-a")
        self.assertEqual(event["subject_staff_id"], "staff-a")
        self.assertEqual(event["record_scope"], "own_records")
        self.assertEqual(event["outcome"], "allowed")
        self.assertEqual(event["occurred_at_utc"], "2027-01-02T11:30:00+00:00")
        self.assertEqual(set(event), {
            "event_id", "venue_id", "actor_staff_id", "subject_staff_id",
            "record_scope", "outcome", "occurred_at_utc", "request_id", "policy_version",
        })

    def test_auth_membership_and_self_identity_are_required(self):
        for principal in (
            SimpleNamespace(authenticated=False, membership_active=True, venue_id="venue-a", staff_id="staff-a"),
            SimpleNamespace(authenticated=True, membership_active=False, venue_id="venue-a", staff_id="staff-a"),
        ):
            with self.assertRaises(PermissionError):
                self.record(principal=principal)
        with self.assertRaises(PermissionError):
            self.record(subject_staff_id="staff-b")
        with self.assertRaises(PermissionError):
            self.record(principal=SimpleNamespace(
                authenticated=True, membership_active=True, venue_id="", staff_id="staff-a"
            ))
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM employee_self_service_read_audit").fetchone()[0], 0)

    def test_idempotent_retry_returns_original_event_and_mismatch_conflicts(self):
        first = self.record()
        self.assertEqual(self.record(), first)
        with self.assertRaises(SelfServiceAuditConflict):
            self.record(policy_version="self-read-v2")
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM employee_self_service_read_audit").fetchone()[0], 1)

    def test_audit_events_are_append_only(self):
        event = self.record()
        with sqlite3.connect(self.db) as conn:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute("UPDATE employee_self_service_read_audit SET outcome='denied' WHERE event_id=?",
                             (event["event_id"],))
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                conn.execute("DELETE FROM employee_self_service_read_audit WHERE event_id=?",
                             (event["event_id"],))

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            self.record(occurred_at=datetime(2027, 1, 2, 12, 30))


if __name__ == "__main__":
    unittest.main()
