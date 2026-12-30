import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from backend.break_correction_store import (
    init_schema, read_break_correction, submit_break_correction,
)


class BreakCorrectionStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        init_schema(self.db)
        self.now = datetime(2026, 12, 30, 14, tzinfo=timezone.utc)
        self.employee = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a"
        )
        self.event = {"venue_id": "venue-a", "staff_id": "staff-a",
                      "event_id": "attendance-1", "event_type": "break_end"}

    def tearDown(self):
        self.db.close()

    def submit(self, **overrides):
        args = dict(principal=self.employee, source_event=self.event,
                    request_id="request-1", shift_id="shift-1",
                    requested_occurred_at=self.now - timedelta(minutes=10),
                    reason="Kiosk tap was missed", submitted_at=self.now)
        args.update(overrides)
        return submit_break_correction(self.db, **args)

    def test_persists_employee_scoped_proposal_and_audit_event(self):
        request = self.submit()
        self.assertEqual(request.status, "PENDING")
        stored = read_break_correction(self.db, principal=self.employee,
                                       request_id="request-1")
        self.assertEqual(stored.event_id, "attendance-1")
        self.assertEqual(stored.reason, "Kiosk tap was missed")
        self.assertEqual(self.db.execute(
            "SELECT action,actor_id FROM break_correction_audit").fetchone(),
            ("SUBMITTED", "actor-a"))
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM break_correction_audit").fetchone()[0], 1)

    def test_exact_retry_is_idempotent(self):
        first = self.submit()
        second = self.submit()
        self.assertEqual(first, second)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM break_correction_audit").fetchone()[0], 1)

    def test_request_id_reuse_with_changed_payload_is_rejected(self):
        self.submit()
        with self.assertRaisesRegex(ValueError, "reused"):
            self.submit(reason="Different explanation")

    def test_only_one_pending_request_per_event_and_employee(self):
        self.submit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.submit(request_id="request-2")
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM break_correction_requests").fetchone()[0], 1)

    def test_non_break_source_event_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "break attendance event"):
            self.submit(source_event={**self.event, "event_type": "clock_in"})
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM break_correction_requests").fetchone()[0], 0)

    def test_foreign_venue_or_employee_source_event_is_denied(self):
        for source in (
            {**self.event, "venue_id": "venue-b"},
            {**self.event, "staff_id": "staff-b"},
        ):
            with self.subTest(source=source), self.assertRaises(PermissionError):
                self.submit(source_event=source)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM break_correction_requests").fetchone()[0], 0)

    def test_employee_cannot_read_another_employee_or_venue_request(self):
        self.submit()
        other_employee = SimpleNamespace(
            authenticated=True, venue_id="venue-a", staff_id="staff-b", actor_id="actor-b")
        other_venue = SimpleNamespace(
            authenticated=True, venue_id="venue-b", staff_id="staff-a", actor_id="actor-c")
        for principal in (other_employee, other_venue):
            with self.subTest(principal=principal), self.assertRaises(LookupError):
                read_break_correction(self.db, principal=principal, request_id="request-1")

    def test_audit_is_append_only(self):
        self.submit()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            self.db.execute("UPDATE break_correction_audit SET action='APPROVED'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "retained"):
            self.db.execute("DELETE FROM break_correction_audit")

    def test_unauthenticated_or_untrusted_principal_is_rejected(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a", actor_id="actor-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a", actor_id=None),
        ):
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                self.submit(principal=principal)


if __name__ == "__main__":
    unittest.main()
