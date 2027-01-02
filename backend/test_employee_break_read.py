import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from employee_break_read import employee_break_read

UTC = timezone.utc
NOW = datetime(2027, 1, 2, 10, tzinfo=UTC)
PRINCIPAL = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="staff-a")


def event(event_id, kind, minutes, *, venue="venue-a", staff="staff-a", shift="shift-1"):
    return {"event_id": event_id, "event_type": kind, "occurred_at": NOW + timedelta(minutes=minutes),
            "venue_id": venue, "staff_id": staff, "shift_id": shift}


def read(**overrides):
    args = dict(principal=PRINCIPAL,
                events=[event("b1", "break_start", 10), event("b2", "break_end", 40),
                        event("other-staff", "break_start", 5, staff="staff-b"),
                        event("other-venue", "break_start", 6, venue="venue-b")],
                adjustments=[], decisions=[], start_at=NOW, end_at=NOW + timedelta(days=7),
                generated_at=NOW)
    args.update(overrides)
    return employee_break_read(**args)


class EmployeeBreakReadTests(unittest.TestCase):
    def test_returns_only_own_completed_break_with_exact_elapsed_duration(self):
        result = read()
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["breaks"][0]["duration_seconds"], 1800)
        self.assertEqual(result["breaks"][0]["status"], "completed")
        self.assertEqual(result["data_scope"], "own_recorded_breaks_only")

    def test_keeps_open_break_open_without_inventing_duration(self):
        result = read(events=[event("b1", "break_start", 10)])
        self.assertEqual(result["breaks"][0]["status"], "in_progress")
        self.assertIsNone(result["breaks"][0]["ended_at"])
        self.assertIsNone(result["breaks"][0]["duration_seconds"])
        self.assertEqual(result["open_break_count"], 1)

    def test_pairs_events_by_shift_and_rejects_cross_shift_end(self):
        with self.assertRaisesRegex(ValueError, "without start"):
            read(events=[event("b1", "break_start", 10, shift="shift-1"),
                         event("b2", "break_end", 20, shift="shift-2")])

    def test_approved_correction_changes_effective_duration_and_is_disclosed(self):
        adjustment = {"venue_id":"venue-a", "staff_id":"staff-a", "original_event_id":"b2",
                      "decision_id":"d1", "request_id":"r1", "corrected_at":NOW + timedelta(minutes=50)}
        decision = {"decision_id":"d1", "decision":"approved", "venue_id":"venue-a", "request_id":"r1"}
        result = read(adjustments=[adjustment], decisions=[decision])
        self.assertEqual(result["breaks"][0]["duration_seconds"], 2400)
        self.assertEqual(result["breaks"][0]["correction_status"], "approved")

    def test_rejects_unapproved_or_mismatched_correction(self):
        adjustment = {"venue_id":"venue-a", "staff_id":"staff-a", "original_event_id":"b2",
                      "decision_id":"d1", "request_id":"r1", "corrected_at":NOW + timedelta(minutes=50)}
        decision = {"decision_id":"d1", "decision":"pending", "venue_id":"venue-a", "request_id":"r1"}
        with self.assertRaisesRegex(ValueError, "lacks matching manager approval"):
            read(adjustments=[adjustment], decisions=[decision])

    def test_foreign_venue_and_employee_events_are_not_disclosed(self):
        result = read()
        self.assertNotIn("other-staff", str(result))
        self.assertNotIn("other-venue", str(result))
        self.assertNotIn("staff-a", str(result))

    def test_requires_authentication_and_trusted_identity(self):
        for principal in (SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="staff-a"),
                          SimpleNamespace(authenticated=True, venue_id="", staff_id="staff-a"),
                          SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None)):
            with self.assertRaises(PermissionError):
                read(principal=principal)

    def test_rejects_naive_times_bad_window_and_boolean_limit(self):
        with self.assertRaises(ValueError):
            read(start_at=datetime(2027, 1, 2, 10))
        with self.assertRaises(ValueError):
            read(end_at=NOW)
        with self.assertRaises(ValueError):
            read(end_at=NOW + timedelta(days=94))
        with self.assertRaises(ValueError):
            read(limit=True)

    def test_rejects_duplicate_or_unlinked_break_events(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read(events=[event("b1", "break_start", 10), event("b1", "break_end", 40)])
        with self.assertRaisesRegex(ValueError, "shift id"):
            read(events=[{**event("b1", "break_start", 10), "shift_id":""}])

    def test_spring_forward_duration_uses_elapsed_instants(self):
        zone = ZoneInfo("Europe/Brussels")
        start = datetime(2026, 3, 29, 1, 30, tzinfo=zone)
        finish = datetime(2026, 3, 29, 3, 30, tzinfo=zone)
        events = [
            {"event_id":"b1", "event_type":"break_start", "occurred_at":start,
             "venue_id":"venue-a", "staff_id":"staff-a", "shift_id":"shift-1"},
            {"event_id":"b2", "event_type":"break_end", "occurred_at":finish,
             "venue_id":"venue-a", "staff_id":"staff-a", "shift_id":"shift-1"},
        ]
        result = read(events=events, start_at=start, end_at=finish)
        self.assertEqual(result["breaks"][0]["duration_seconds"], 3600)


if __name__ == "__main__":
    unittest.main()
