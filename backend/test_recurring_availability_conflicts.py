import unittest
from datetime import date, datetime

from backend.recurring_availability_conflicts import preview_recurring_availability_conflicts


class RecurringAvailabilityConflictTests(unittest.TestCase):
    def template(self, kind="unavailable", weekday=0, start="09:00", end="12:00"):
        return {"preference_id": "pref-1", "revision": 2, "venue_id": "v1",
                "employee_id": "s1", "kind": kind, "weekday": weekday,
                "local_start": start, "local_end": end, "timezone": "Europe/Brussels",
                "starts_on": "2026-01-01", "ends_on": None, "status": "active"}

    def shift(self, sid, staff="s1", venue="v1", start="2026-12-21T09:30:00+01:00",
              end="2026-12-21T10:30:00+01:00"):
        return {"id": sid, "staff_id": staff, "venue_id": venue,
                "start_utc": datetime.fromisoformat(start),
                "end_utc": datetime.fromisoformat(end)}

    def test_unavailable_returns_exact_overlap(self):
        result = preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
            template=self.template(), occurrence_date=date(2026, 12, 21), shifts=[self.shift("sh1")])
        self.assertEqual(result["state"], "review_required")
        self.assertEqual(result["conflicts"][0]["overlap_start_utc"], "2026-12-21T08:30:00+00:00")
        self.assertEqual(result["conflicts"][0]["overlap_end_utc"], "2026-12-21T09:30:00+00:00")
        self.assertEqual(result["preference_revision"], 2)

    def test_available_is_informational_not_blocking(self):
        result = preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
            template=self.template(kind="available"), occurrence_date=date(2026, 12, 21),
            shifts=[self.shift("sh1")])
        self.assertEqual(result["state"], "informational_match")
        self.assertEqual(result["conflicts"], [])
        self.assertEqual(len(result["matches"]), 1)

    def test_adjacent_interval_does_not_overlap(self):
        result = preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
            template=self.template(), occurrence_date=date(2026, 12, 21),
            shifts=[self.shift("sh1", start="2026-12-21T12:00:00+01:00",
                               end="2026-12-21T13:00:00+01:00")])
        self.assertEqual(result["state"], "no_overlap")

    def test_other_employee_is_not_disclosed(self):
        result = preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
            template=self.template(), occurrence_date=date(2026, 12, 21),
            shifts=[self.shift("sh1", staff="s2")])
        self.assertEqual(result["conflicts"], [])

    def test_cross_venue_input_rejected(self):
        with self.assertRaises(PermissionError):
            preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
                template=self.template(), occurrence_date=date(2026, 12, 21),
                shifts=[self.shift("sh1", venue="v2")])

    def test_dst_gap_has_no_partial_interval(self):
        result = preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
            template=self.template(weekday=6, start="02:30", end="03:30"),
            occurrence_date=date(2027, 3, 28), shifts=[])
        self.assertEqual(result["state"], "review_required")
        self.assertEqual(result["reason"], "dst_gap")
        self.assertNotIn("occurrence_start_utc", result)

    def test_missing_shift_source_is_not_silently_treated_as_empty(self):
        with self.assertRaisesRegex(ValueError, "missing data is not an empty roster"):
            preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
                template=self.template(), occurrence_date=date(2026, 12, 21), shifts=None)

    def test_invalid_shift_source_shape_rejected(self):
        with self.assertRaisesRegex(ValueError, "trusted sequence"):
            preview_recurring_availability_conflicts(venue_id="v1", staff_id="s1",
                template=self.template(), occurrence_date=date(2026, 12, 21), shifts={"items": []})

    def test_preference_scope_mismatch_rejected(self):
        with self.assertRaises(PermissionError):
            preview_recurring_availability_conflicts(venue_id="v2", staff_id="s1",
                template=self.template(), occurrence_date=date(2026, 12, 21), shifts=[])


if __name__ == "__main__":
    unittest.main()
