"""Focused DST resolution tests using synthetic recurring preferences."""
import unittest
from datetime import date

from backend.staff_recurring_availability_dst import resolve_preference_occurrence


def template(start="09:00", end="17:00", weekday=6, zone="Europe/Brussels"):
    return {"preference_id": "pref-synthetic", "revision": 3, "weekday": weekday,
            "local_start": start, "local_end": end, "timezone": zone,
            "starts_on": "2026-01-01", "ends_on": None, "status": "active"}


class DstResolutionTests(unittest.TestCase):
    def test_winter_and_summer_unique_offsets(self):
        winter = resolve_preference_occurrence(template(weekday=6), date(2027, 1, 10))
        summer = resolve_preference_occurrence(template(weekday=6), date(2027, 7, 11))
        self.assertEqual(winter["state"], "preference_resolved")
        self.assertEqual(summer["state"], "preference_resolved")
        self.assertTrue(winter["start"]["local"].endswith("+01:00"))
        self.assertTrue(summer["start"]["local"].endswith("+02:00"))

    def test_spring_gap_is_unresolved_without_partial_interval(self):
        result = resolve_preference_occurrence(template("02:30", "04:00"), date(2027, 3, 28))
        self.assertEqual((result["state"], result["reason"]), ("preference_unresolved", "dst_gap"))
        self.assertIsNone(result["start"])
        self.assertIsNone(result["end"])

    def test_autumn_fold_is_unresolved(self):
        result = resolve_preference_occurrence(template("02:30", "04:00"), date(2027, 10, 31))
        self.assertEqual(result["reason"], "dst_fold_requires_review")
        self.assertIsNone(result["start"])

    def test_invalid_zone_fails_closed(self):
        with self.assertRaises(ValueError):
            resolve_preference_occurrence(template(zone="Not/A_Zone"), date(2027, 1, 10))

    def test_host_timezone_independent_and_provenance_preserved(self):
        result = resolve_preference_occurrence(template(weekday=6), date(2027, 1, 10))
        self.assertEqual((result["preference_id"], result["revision"]), ("pref-synthetic", 3))
        self.assertEqual(result["timezone"], "Europe/Brussels")
        self.assertEqual(result["start"]["utc"], "2027-01-10T08:00:00+00:00")

    def test_non_applicable_date_returns_none(self):
        self.assertIsNone(resolve_preference_occurrence(template(weekday=6), date(2027, 1, 11)))

    def test_rejects_empty_preference_identity(self):
        invalid = template()
        invalid["preference_id"] = " "
        with self.assertRaisesRegex(ValueError, "preference identity"):
            resolve_preference_occurrence(invalid, date(2027, 1, 10))

    def test_rejects_non_positive_or_boolean_revision(self):
        for revision in (0, -1, True, "3"):
            invalid = template()
            invalid["revision"] = revision
            with self.subTest(revision=revision):
                with self.assertRaisesRegex(ValueError, "preference revision"):
                    resolve_preference_occurrence(invalid, date(2027, 1, 10))


if __name__ == "__main__":
    unittest.main()
