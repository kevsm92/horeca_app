import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.employee_recurring_availability_correction import (
    submit_availability_correction, review_availability_correction,
)

ROOT = Path(__file__).parent


class AvailabilityCorrectionWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript((ROOT / "migrations/2026-12-10_staff_identity.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-24_recurring_weekly_availability.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-25_availability_correction_requests.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-25_availability_correction_request_guards.sql").read_text())
        self.db.execute("INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
                        ("staff-a", "venue-a", "Synthetic employee", "active",
                         "2026-12-25T00:00:00Z", "2026-12-25T00:00:00Z"))
        self.db.execute(
            """INSERT INTO staff_weekly_availability_preference
               (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("venue-a", "pref-a", "staff-a", 1, "09:00", "17:00", "Europe/Brussels",
             "2027-01-04", None, "Preferred", "active", 3,
             "2026-12-25T09:00:00Z", "2026-12-25T09:00:00Z"))
        self.db.commit()
        self.employee = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")
        self.manager = SimpleNamespace(authenticated=True, venue_id="venue-a",
                                        staff_id="manager-a", can_manage_staff=True)

    def tearDown(self):
        self.db.close()

    def submit(self):
        return submit_availability_correction(
            db=self.db, principal=self.employee, request_id="req-1", preference_id="pref-a",
            requested_local_start="10:00", requested_local_end="18:00",
            reason="Availability changed", recorded_at_utc="2026-12-25T10:00:00Z")

    def test_employee_can_submit_idempotently_without_mutating_preference(self):
        self.assertTrue(self.submit())
        self.assertFalse(self.submit())
        row = self.db.execute(
            "SELECT revision,local_start,local_end FROM staff_weekly_availability_preference"
        ).fetchone()
        self.assertEqual(row, (3, "09:00", "17:00"))
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM staff_weekly_availability_correction_event"
        ).fetchone()[0], 1)

    def test_manager_approval_is_audited_but_does_not_apply_change(self):
        self.submit()
        self.assertTrue(review_availability_correction(
            db=self.db, principal=self.manager, request_id="req-1", decision="approved",
            event_id="review-1", reviewed_at_utc="2026-12-25T11:00:00Z",
            review_note="Approved for separate revision"))
        self.assertEqual(self.db.execute(
            "SELECT status FROM staff_weekly_availability_correction_request"
        ).fetchone()[0], "approved")
        self.assertEqual(self.db.execute(
            "SELECT revision,local_start,local_end FROM staff_weekly_availability_preference"
        ).fetchone(), (3, "09:00", "17:00"))
        with self.assertRaisesRegex(RuntimeError, "already reviewed"):
            review_availability_correction(
                db=self.db, principal=self.manager, request_id="req-1", decision="approved",
                event_id="review-2", reviewed_at_utc="2026-12-25T12:00:00Z")

    def test_employee_cannot_review_and_other_venue_cannot_read_or_review(self):
        self.submit()
        with self.assertRaisesRegex(PermissionError, "permission"):
            review_availability_correction(
                db=self.db, principal=self.employee, request_id="req-1", decision="rejected",
                event_id="review-1", reviewed_at_utc="2026-12-25T11:00:00Z")
        foreign = SimpleNamespace(authenticated=True, venue_id="venue-b",
                                  staff_id="manager-b", can_manage_staff=True)
        with self.assertRaisesRegex(PermissionError, "not found"):
            review_availability_correction(
                db=self.db, principal=foreign, request_id="req-1", decision="rejected",
                event_id="review-2", reviewed_at_utc="2026-12-25T11:00:00Z")

    def test_stale_preference_cannot_be_approved(self):
        self.submit()
        self.db.execute(
            "UPDATE staff_weekly_availability_preference SET revision=4 WHERE preference_id='pref-a'"
        )
        self.db.commit()
        with self.assertRaisesRegex(RuntimeError, "stale"):
            review_availability_correction(
                db=self.db, principal=self.manager, request_id="req-1", decision="approved",
                event_id="review-1", reviewed_at_utc="2026-12-25T11:00:00Z")
        self.assertEqual(self.db.execute(
            "SELECT status FROM staff_weekly_availability_correction_request"
        ).fetchone()[0], "pending")

    def test_request_rows_cannot_be_rewritten_or_deleted(self):
        self.submit()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "lifecycle is immutable"):
            self.db.execute(
                """UPDATE staff_weekly_availability_correction_request
                   SET reason='silently changed', status='approved',
                       reviewed_by='manager-a', reviewed_at_utc='2026-12-25T11:00:00Z'
                   WHERE venue_id='venue-a' AND request_id='req-1'"""
            )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "retained for audit"):
            self.db.execute(
                "DELETE FROM staff_weekly_availability_correction_request "
                "WHERE venue_id='venue-a' AND request_id='req-1'"
            )
        self.assertEqual(self.db.execute(
            "SELECT status,reason FROM staff_weekly_availability_correction_request"
        ).fetchone(), ("pending", "Availability changed"))

        self.assertTrue(review_availability_correction(
            db=self.db, principal=self.manager, request_id="req-1", decision="rejected",
            event_id="review-guard", reviewed_at_utc="2026-12-25T11:00:00Z"))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "lifecycle is immutable"):
            self.db.execute(
                """UPDATE staff_weekly_availability_correction_request
                   SET review_note='rewritten' WHERE venue_id='venue-a' AND request_id='req-1'"""
            )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "retained for audit"):
            self.db.execute(
                "DELETE FROM staff_weekly_availability_correction_request "
                "WHERE venue_id='venue-a' AND request_id='req-1'"
            )

    def test_invalid_times_and_untrusted_identity_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid 24-hour"):
            submit_availability_correction(
                db=self.db, principal=self.employee, request_id="req-bad", preference_id="pref-a",
                requested_local_start="25:00", requested_local_end="26:00",
                reason="Correction", recorded_at_utc="2026-12-25T10:00:00Z")
        unauthenticated = SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a")
        with self.assertRaisesRegex(PermissionError, "authentication"):
            submit_availability_correction(
                db=self.db, principal=unauthenticated, request_id="req-x", preference_id="pref-a",
                requested_local_start="10:00", requested_local_end="18:00",
                reason="Correction", recorded_at_utc="2026-12-25T10:00:00Z")


if __name__ == "__main__":
    unittest.main()
