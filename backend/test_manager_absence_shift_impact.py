import unittest
from types import SimpleNamespace
from backend.manager_absence_shift_impact import manager_absence_shift_impact


class ManagerAbsenceShiftImpactTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="v1")
        self.absences = [
            {"venue_id":"v1","staff_id":"s1","absence_id":"a1","start_date":"2026-12-26","end_date":"2026-12-27","status":"approved","diagnosis":"private"},
            {"venue_id":"v1","staff_id":"s2","absence_id":"a2","start_date":"2026-12-26","end_date":"2026-12-26","status":"rejected"},
            {"venue_id":"v2","staff_id":"s1","absence_id":"a3","start_date":"2026-12-26","end_date":"2026-12-27","status":"approved"},
        ]
        self.shifts = [
            {"venue_id":"v1","staff_id":"s1","shift_id":"sh1","shift_date":"2026-12-26"},
            {"venue_id":"v1","staff_id":"s1","shift_id":"sh2","shift_date":"2026-12-28"},
            {"venue_id":"v1","staff_id":"s2","shift_id":"sh3","shift_date":"2026-12-26"},
            {"venue_id":"v2","staff_id":"s1","shift_id":"sh4","shift_date":"2026-12-26"},
        ]

    def call_it(self, **kw):
        args = dict(principal=self.manager, absences=self.absences, shifts=self.shifts,
                    start_date="2026-12-26", end_date="2026-12-31")
        args.update(kw)
        return manager_absence_shift_impact(**args)

    def test_only_active_same_venue_absences_match_scheduled_shifts(self):
        result = self.call_it()
        self.assertEqual([x["shift_id"] for x in result["impacted_shifts"]], ["sh1"])
        self.assertEqual(result["impacted_shifts"][0]["attendance_status"], "not_inferred")

    def test_sensitive_absence_fields_are_not_projected(self):
        row = self.call_it()["impacted_shifts"][0]
        self.assertEqual(set(row), {"shift_id","staff_id","shift_date","absence_id","absence_status","attendance_status"})
        self.assertNotIn("diagnosis", str(row))

    def test_authentication_and_manager_role_required(self):
        for p in (SimpleNamespace(authenticated=False, role="manager", venue_id="v1"),
                  SimpleNamespace(authenticated=True, role="staff", venue_id="v1")):
            with self.assertRaises(PermissionError):
                self.call_it(principal=p)

    def test_trusted_venue_required(self):
        with self.assertRaises(PermissionError):
            self.call_it(principal=SimpleNamespace(authenticated=True, role="manager", venue_id=None))

    def test_invalid_window_and_limit_fail_closed(self):
        for kw in ({"start_date":"26-12-2026"}, {"start_date":"2027-01-01","end_date":"2026-12-26"},
                   {"start_date":"2026-01-01","end_date":"2026-02-01"}, {"limit":501}):
            with self.assertRaises(ValueError):
                self.call_it(**kw)

    def test_malformed_matching_shift_or_absence_fails_closed(self):
        with self.assertRaises(ValueError):
            self.call_it(shifts=[{"venue_id":"v1","staff_id":"s1","shift_id":"x","shift_date":"26/12/2026"}])
        with self.assertRaises(ValueError):
            self.call_it(absences=[dict(self.absences[0], end_date="2026-12-01")])

    def test_bounded_deterministic_output(self):
        self.assertEqual(self.call_it(limit=1), self.call_it(limit=1))
        with self.assertRaises(ValueError):
            self.call_it(limit=True)


if __name__ == "__main__":
    unittest.main()
