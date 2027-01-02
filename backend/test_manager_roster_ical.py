import unittest
from types import SimpleNamespace
from unittest.mock import patch
from manager_roster_ical import export_manager_roster_ical

P = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
ROSTER = {"venue_id":"fictional-a","week_start":"2026-11-30","status":"published","revision":3,
          "shifts":[{"venue_id":"fictional-a","shift_id":"shift-1","staff_id":"fictional-staff-1",
                     "station_id":"bar","starts_at":"2026-11-30T22:00:00+01:00","ends_at":"2026-12-01T02:00:00+01:00"}]}

class Tests(unittest.TestCase):
    def export(self, roster=ROSTER):
        with patch("manager_roster_ical.manager_roster_snapshot", return_value=roster):
            return export_manager_roster_ical(principal=P, db=object(), week_start="2026-11-30")

    def test_cross_midnight_and_attendance_boundary(self):
        value = self.export()
        self.assertIn("DTSTART:20261130T210000Z\r\nDTEND:20261201T010000Z", value)
        self.assertIn("schedule only; not attendance", value)
        self.assertIn("STATUS:CONFIRMED", value)
        self.assertNotIn("EMAIL:", value)

    def test_draft_is_tentative(self):
        self.assertIn("STATUS:TENTATIVE", self.export({**ROSTER, "status":"draft"}))

    def test_missing_and_cross_venue_fail(self):
        for roster in ({**ROSTER,"status":"missing"},
                       {**ROSTER,"shifts":[{**ROSTER["shifts"][0],"venue_id":"other"}]}):
            with self.assertRaises(ValueError): self.export(roster)

    def test_invalid_duplicate_and_injected_shift_fail(self):
        shift = ROSTER["shifts"][0]
        for shifts in ([{**shift,"ends_at":"2026-11-30T21:00:00+01:00"}],
                       [shift,shift], [{**shift,"station_id":"bar\nATTENDEE:bad"}]):
            with self.assertRaises(ValueError): self.export({**ROSTER,"shifts":shifts})

    def test_manager_gate_delegated(self):
        with patch("manager_roster_ical.manager_roster_snapshot", side_effect=PermissionError("forbidden")):
            with self.assertRaises(PermissionError):
                export_manager_roster_ical(principal=P, db=object(), week_start="2026-11-30")

if __name__ == "__main__":
    unittest.main()
