import unittest
from datetime import date, datetime

from backend.staff_recurring_availability_date import preference_for_date


class PreferenceDateTests(unittest.TestCase):
    def setUp(self):
        self.template = {
            "preference_id": "pref-demo", "revision": 2, "weekday": 0,
            "starts_on": "2027-01-04", "ends_on": "2027-02-01",
            "local_start": "09:00", "local_end": "17:00",
            "timezone": "Europe/Brussels", "status": "active",
        }

    def test_expands_only_matching_weekday_inside_inclusive_effective_range(self):
        self.assertIsNone(preference_for_date(self.template, date(2027, 1, 3)))
        self.assertEqual(preference_for_date(self.template, date(2027, 1, 4))["revision"], 2)
        self.assertIsNone(preference_for_date(self.template, date(2027, 2, 8)))

    def test_inactive_template_is_not_expanded(self):
        self.template["status"] = "revoked"
        self.assertIsNone(preference_for_date(self.template, date(2027, 1, 4)))

    def test_output_preserves_timezone_and_defers_dst_instant_resolution(self):
        result = preference_for_date(self.template, date(2027, 1, 11))
        self.assertEqual(result["timezone"], "Europe/Brussels")
        self.assertEqual(result["instant_resolution"], "deferred_dst_policy_required")
        self.assertEqual(result["meaning"], "advisory_preference_not_availability_guarantee")

    def test_rejects_malformed_template_and_datetime_input(self):
        with self.assertRaisesRegex(ValueError, "invalid recurring"):
            preference_for_date({}, date(2027, 1, 4))
        with self.assertRaisesRegex(ValueError, "calendar date"):
            preference_for_date(self.template, datetime(2027, 1, 4))


if __name__ == "__main__":
    unittest.main()
