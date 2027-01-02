import unittest
from datetime import date
from types import SimpleNamespace

from backend.manager_recurring_availability import manager_recurring_availability

P = SimpleNamespace(
    authenticated=True, role="manager", venue_id="venue-a",
    capabilities=frozenset({"staff.availability.review"}),
)
PREF = {
    "preference_id": "pref-a", "venue_id": "venue-a", "employee_id": "staff-a",
    "weekday": 0, "local_start": "09:00", "local_end": "17:00",
    "timezone": "Europe/Brussels", "starts_on": "2027-01-04",
    "ends_on": None, "status": "active", "label": "private note not for planner",
}


def project(preferences, **kwargs):
    values = dict(principal=P, preferences=preferences,
                  week_start=date(2027, 1, 4))
    values.update(kwargs)
    return manager_recurring_availability(**values)


class ManagerRecurringAvailabilityTests(unittest.TestCase):
    def test_projects_only_applicable_active_preference(self):
        result = project([PREF])
        self.assertEqual(result["count"], 1)
        row = result["preferences"][0]
        self.assertEqual((row["employee_id"], row["date"]), ("staff-a", "2027-01-04"))
        self.assertEqual(row["local_start"], "09:00")
        self.assertNotIn("label", row)
        self.assertNotIn("venue_id", row)
        self.assertEqual(result["semantics"],
                         "employee_declared_preference_not_shift_or_attendance")

    def test_excludes_foreign_venue_and_revoked_preferences(self):
        foreign = dict(PREF, preference_id="foreign", venue_id="venue-b",
                       malformed="ignored")
        revoked = dict(PREF, preference_id="revoked", status="revoked")
        self.assertEqual(project([foreign, revoked])["preferences"], [])

    def test_effective_dates_and_weekday_are_applied(self):
        ends = dict(PREF, ends_on="2027-01-10")
        next_week = project([ends], week_start=date(2027, 1, 11))
        self.assertEqual(next_week["preferences"], [])
        sunday = dict(PREF, weekday=6)
        result = project([sunday])
        self.assertEqual(result["preferences"][0]["date"], "2027-01-10")

    def test_authentication_role_capability_and_venue_are_required(self):
        principals = [
            SimpleNamespace(authenticated=False, role="manager", venue_id="venue-a",
                            capabilities=P.capabilities),
            SimpleNamespace(authenticated=True, role="staff", venue_id="venue-a",
                            capabilities=P.capabilities),
            SimpleNamespace(authenticated=True, role="manager", venue_id=None,
                            capabilities=P.capabilities),
            SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a",
                            capabilities=frozenset()),
        ]
        for principal in principals:
            with self.subTest(principal=principal), self.assertRaises(PermissionError):
                project([PREF], principal=principal)

    def test_rejects_bad_week_timezone_and_limits(self):
        for kwargs in ({"week_start": date(2027, 1, 5)},
                       {"venue_timezone": "Mars/Olympus"},
                       {"limit": True}, {"limit": 501}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                project([PREF], **kwargs)

    def test_rejects_duplicate_ids_and_malformed_same_venue_rows(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            project([PREF, PREF])
        with self.assertRaisesRegex(ValueError, "timezone"):
            project([dict(PREF, timezone="UTC")])
        with self.assertRaisesRegex(ValueError, "interval"):
            project([dict(PREF, local_end="08:00")])

    def test_preferences_do_not_become_attendance_or_shifts(self):
        row = project([PREF])["preferences"][0]
        self.assertNotIn("clocked_in", row)
        self.assertNotIn("attendance", row)
        self.assertNotIn("shift_id", row)

    def test_pagination_is_stable_and_reports_total_and_continuation(self):
        rows = [dict(PREF, preference_id=f"pref-{i}", employee_id=f"staff-{i}") for i in range(3)]
        first = project(rows, limit=2)
        second = project(rows, limit=2, offset=first["next_offset"])
        self.assertEqual(first["total_count"], 3)
        self.assertEqual(first["count"], 2)
        self.assertTrue(first["has_more"])
        self.assertEqual(first["next_offset"], 2)
        self.assertEqual(second["count"], 1)
        self.assertFalse(second["has_more"])
        self.assertIsNone(second["next_offset"])
        self.assertEqual([r["preference_id"] for r in first["preferences"] + second["preferences"]],
                         ["pref-0", "pref-1", "pref-2"])

    def test_rejects_boolean_negative_and_excessive_offsets(self):
        for offset in (True, -1, 100001):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                project([PREF], offset=offset)


if __name__ == "__main__":
    unittest.main()
