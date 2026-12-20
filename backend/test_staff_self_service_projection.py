import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from backend.staff_self_service_projection import employee_self_service


class SelfServiceProjectionTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1")
        self.profile = {"venue_id":"v1","staff_id":"s1","display_name":"Alex Example",
                        "position":"Server","station_ids":["floor"],"employment_status":"active",
                        "salary":99999,"diagnosis":"must-not-leak"}
        self.shifts = [
            {"venue_id":"v1","staff_id":"s1","shift_id":"sh1","starts_at":"2026-12-11T09:00:00+01:00",
             "ends_at":"2026-12-11T17:00:00+01:00","station_id":"floor","status":"published",
             "manager_note":"private"},
            {"venue_id":"v1","staff_id":"s2","shift_id":"other","starts_at":"x","ends_at":"y"},
            {"venue_id":"v2","staff_id":"s1","shift_id":"foreign","starts_at":"x","ends_at":"y"},
        ]
        self.now = datetime(2026,12,11,7,tzinfo=timezone.utc)

    def call_projection(self, **kw):
        args = dict(principal=self.principal, venue_id="v1", staff_id="s1",
            profile=self.profile, shifts=self.shifts,
            attendance_events=[{"venue_id":"v1","staff_id":"s1","event_id":"e1",
                "event_type":"clock_in","occurred_at":"2026-12-10T07:00:00Z","timezone":"Europe/Brussels",
                "ip_address":"private"}],
            break_events=[{"venue_id":"v1","staff_id":"s1","event_id":"b1","shift_id":"sh1",
                "kind":"BREAK_START","occurred_at_utc":"2026-12-11T12:00:00Z",
                "venue_timezone":"Europe/Brussels","utc_offset_minutes":60,
                "recorded_at_utc":"2026-12-11T12:00:01Z","source":"kiosk",
                "device_secret":"must-not-leak"},
                {"venue_id":"v1","staff_id":"s2","event_id":"other","shift_id":"sh2",
                 "kind":"BREAK_START","occurred_at_utc":"invalid"}],
            availability_requests=[{"venue_id":"v1","staff_id":"s1","request_id":"a1",
                "starts_at":"x","ends_at":"y","status":"pending","revision":1,"manager_comment":"private"}],
            generated_at=self.now)
        args.update(kw)
        return employee_self_service(**args)

    def test_only_own_venue_records_and_allowlisted_fields(self):
        result = self.call_projection()
        self.assertEqual([x["shift_id"] for x in result["upcoming_shifts"]], ["sh1"])
        self.assertNotIn("salary", result["staff"])
        self.assertNotIn("diagnosis", result["staff"])
        self.assertNotIn("manager_note", result["upcoming_shifts"][0])
        self.assertNotIn("ip_address", result["attendance_events"][0])
        self.assertNotIn("manager_comment", result["availability_requests"][0])
        self.assertEqual(result["data_scope"], "own_records_only")
        self.assertEqual(len(result["break_events"]), 1)
        self.assertEqual(result["break_events"][0]["event_id"], "b1")
        self.assertNotIn("device_secret", result["break_events"][0])

    def test_auth_venue_and_identity_are_required(self):
        self.principal.authenticated = False
        with self.assertRaises(PermissionError): self.call_projection()
        self.principal.authenticated = True
        with self.assertRaises(PermissionError): self.call_projection(venue_id="v2")
        with self.assertRaises(PermissionError): self.call_projection(staff_id="s2")

    def test_upcoming_shifts_are_future_only_and_sorted_by_absolute_time(self):
        shifts = [
            {"venue_id":"v1","staff_id":"s1","shift_id":"later",
             "starts_at":"2026-12-11T12:00:00+01:00","ends_at":"2026-12-11T20:00:00+01:00"},
            {"venue_id":"v1","staff_id":"s1","shift_id":"earlier",
             "starts_at":"2026-12-11T07:30:00Z","ends_at":"2026-12-11T15:30:00Z"},
            {"venue_id":"v1","staff_id":"s1","shift_id":"past",
             "starts_at":"2026-12-11T06:59:00Z","ends_at":"2026-12-11T07:30:00Z"},
        ]
        result = self.call_projection(shifts=shifts)
        self.assertEqual([x["shift_id"] for x in result["upcoming_shifts"]],
                         ["earlier", "later"])

    def test_current_shift_is_separate_from_upcoming_and_past(self):
        shifts = [
            {"venue_id":"v1","staff_id":"s1","shift_id":"current",
             "starts_at":"2026-12-11T06:30:00Z","ends_at":"2026-12-11T08:30:00Z"},
            {"venue_id":"v1","staff_id":"s1","shift_id":"future",
             "starts_at":"2026-12-11T09:00:00Z","ends_at":"2026-12-11T17:00:00Z"},
            {"venue_id":"v1","staff_id":"s1","shift_id":"past",
             "starts_at":"2026-12-11T05:00:00Z","ends_at":"2026-12-11T06:00:00Z"},
        ]
        result = self.call_projection(shifts=shifts)
        self.assertEqual(result["current_shift"]["shift_id"], "current")
        self.assertEqual([x["shift_id"] for x in result["upcoming_shifts"]], ["future"])

    def test_no_current_shift_is_explicit_null(self):
        result = self.call_projection(shifts=[])
        self.assertIsNone(result["current_shift"])

    def test_shift_timestamps_must_be_timezone_aware(self):
        shifts = [{"venue_id":"v1","staff_id":"s1","shift_id":"bad",
                   "starts_at":"2026-12-11T09:00:00",
                   "ends_at":"2026-12-11T17:00:00Z"}]
        with self.assertRaisesRegex(ValueError, "timezone"):
            self.call_projection(shifts=shifts)

    def test_profile_must_be_owned(self):
        with self.assertRaises(PermissionError):
            self.call_projection(profile=dict(self.profile, staff_id="s2"))

    def test_timestamp_must_be_aware(self):
        with self.assertRaises(ValueError):
            self.call_projection(generated_at=datetime(2026,12,10))

if __name__ == "__main__":
    unittest.main()
