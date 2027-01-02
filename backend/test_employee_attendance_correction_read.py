import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from backend.employee_attendance_correction_read import employee_attendance_correction_read

UTC = timezone.utc
NOW = datetime(2026, 12, 27, 0, tzinfo=UTC)
P = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1")
ROW = {
    "request_id": "r1", "venue_id": "v1", "staff_id": "s1",
    "source_event_type": "clock_in", "proposed_occurred_at": NOW - timedelta(minutes=8),
    "reason_code": "MISSED_PUNCH", "status": "pending_review",
    "submitted_at": NOW, "revision": 1, "manager_note": "private",
    "reviewer_id": "manager-private", "device_id": "private-device",
}

def read(**overrides):
    args = dict(principal=P, requests=[ROW], start_at=NOW-timedelta(days=1),
                end_at=NOW+timedelta(days=1), generated_at=NOW, limit=100)
    args.update(overrides)
    return employee_attendance_correction_read(**args)

class EmployeeAttendanceCorrectionReadTests(unittest.TestCase):
    def test_reads_own_pending_request_with_allowlisted_fields(self):
        result = read()["requests"][0]
        self.assertEqual(result["status"], "pending_review")
        self.assertEqual(result["reason_code"], "MISSED_PUNCH")
        self.assertEqual(set(result), {"request_id", "source_event_type",
            "proposed_occurred_at", "reason_code", "status", "submitted_at", "revision"})

    def test_filters_other_employee_and_venue(self):
        foreign = dict(ROW, request_id="foreign", venue_id="v2", staff_id="s2")
        self.assertEqual(len(read(requests=[ROW, foreign])["requests"]), 1)

    def test_requires_authenticated_trusted_employee_scope(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="v1", staff_id="s1"),
            SimpleNamespace(authenticated=True, venue_id=None, staff_id="s1"),
            SimpleNamespace(authenticated=True, venue_id="v1", staff_id=None),
        ):
            with self.assertRaises(PermissionError):
                read(principal=principal)

    def test_supports_final_states_without_exposing_reviewer_details(self):
        for status in ("approved", "rejected", "withdrawn"):
            result = read(requests=[dict(ROW, status=status)])["requests"][0]
            self.assertEqual(result["status"], status)
            self.assertNotIn("reviewer_id", result)

    def test_rejects_invalid_status_event_reason_and_revision(self):
        for changes in ({"status": "silently_passed"}, {"source_event_type": "manual_override"},
                        {"reason_code": "MEDICAL"}, {"revision": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                read(requests=[dict(ROW, **changes)])

    def test_rejects_duplicate_own_request_ids(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read(requests=[ROW, dict(ROW)])

    def test_rejects_naive_times_and_invalid_window(self):
        with self.assertRaises(ValueError):
            read(start_at=datetime(2026, 12, 26), end_at=NOW+timedelta(days=1))
        with self.assertRaises(ValueError):
            read(start_at=NOW, end_at=NOW)
        with self.assertRaises(ValueError):
            read(end_at=NOW+timedelta(days=94))

    def test_bounds_limit_and_does_not_mutate_input(self):
        before = dict(ROW)
        with self.assertRaises(ValueError):
            read(limit=True)
        self.assertEqual(read()["requests"][0]["request_id"], "r1")
        self.assertEqual(ROW, before)

if __name__ == "__main__":
    unittest.main()
