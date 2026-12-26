import unittest
from types import SimpleNamespace
from backend.staff_absence_overlap import find_overlapping_absence_requests


class EmployeeAbsenceOverlapTests(unittest.TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(authenticated=True, venue_id="v1", staff_id="s1")
        self.requests = [
            {"venue_id":"v1","staff_id":"s1","request_id":"a1","start_date":"2026-12-26","end_date":"2026-12-28","status":"approved","diagnosis":"private"},
            {"venue_id":"v1","staff_id":"s1","request_id":"a2","start_date":"2026-12-29","end_date":"2026-12-30","status":"pending_review"},
            {"venue_id":"v1","staff_id":"s1","request_id":"a3","start_date":"2026-12-27","end_date":"2026-12-29","status":"withdrawn"},
            {"venue_id":"v1","staff_id":"s1","request_id":"a4","start_date":"2026-12-27","end_date":"2026-12-29","status":"rejected"},
            {"venue_id":"v2","staff_id":"s1","request_id":"a5","start_date":"2026-12-27","end_date":"2026-12-29","status":"approved"},
            {"venue_id":"v1","staff_id":"s2","request_id":"a6","start_date":"2026-12-27","end_date":"2026-12-29","status":"approved"},
        ]

    def call_it(self, **kw):
        args = dict(principal=self.principal, start_date="2026-12-28",
                    end_date="2026-12-29", requests=self.requests)
        args.update(kw)
        return find_overlapping_absence_requests(**args)

    def test_inclusive_overlap_returns_only_own_active_same_venue_requests(self):
        rows = self.call_it()
        self.assertEqual([row["request_id"] for row in rows], ["a1", "a2"])

    def test_projection_excludes_medical_and_free_text_fields(self):
        rows = self.call_it()
        self.assertEqual(set(rows[0]), {"request_id", "start_date", "end_date", "status"})
        self.assertNotIn("diagnosis", str(rows))

    def test_excludes_current_request_for_edit_and_is_deterministic(self):
        self.assertEqual([x["request_id"] for x in self.call_it(exclude_request_id="a1")], ["a2"])
        self.assertEqual(self.call_it(), self.call_it())

    def test_authentication_and_trusted_employee_scope_required(self):
        for principal in (SimpleNamespace(authenticated=False, venue_id="v1", staff_id="s1"),
                          SimpleNamespace(authenticated=True, venue_id="v1", staff_id=None)):
            with self.assertRaises(PermissionError):
                self.call_it(principal=principal)

    def test_invalid_candidate_or_stored_interval_fails_closed(self):
        for changes in ({"start_date":"28/12/2026"}, {"start_date":"2026-12-30","end_date":"2026-12-29"}):
            with self.assertRaises(ValueError):
                self.call_it(**changes)
        with self.assertRaises(ValueError):
            self.call_it(requests=[dict(self.requests[0], end_date="2026-12-01")])

    def test_adjacent_non_overlapping_dates_do_not_match(self):
        rows = self.call_it(start_date="2026-12-31", end_date="2026-12-31")
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
