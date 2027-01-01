import unittest
from datetime import datetime, timedelta, timezone

from station_role_eligibility import station_assignment_eligibility


class StationRoleEligibilityTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
        self.membership = {"venue_id": "venue-a", "staff_id": "staff-a",
                           "status": "active", "revision": 2}
        self.station = {"venue_id": "venue-a", "id": "kitchen",
                        "required_role_codes": ["shift_lead"]}
        self.grant = {"venue_id": "venue-a", "staff_id": "staff-a",
                      "role_code": "shift_lead", "permission_set_version": "v1",
                      "revoked_at": None,
                      "expires_at": (self.now + timedelta(days=1)).isoformat()}

    def check(self, **kw):
        args = dict(venue_id="venue-a", staff_id="staff-a", station=self.station,
                    membership=self.membership, grants=[self.grant], as_of=self.now,
                    enabled_permission_set_versions={"v1"})
        args.update(kw)
        return station_assignment_eligibility(**args)

    def test_active_matching_grant_allows_assignment_without_returning_grant_data(self):
        result = self.check()
        self.assertEqual(result["matched_role_code"], "shift_lead")
        self.assertTrue(result["eligible"])
        self.assertNotIn("grant_id", result)

    def test_no_station_requirement_is_explicitly_unrestricted(self):
        result = self.check(station={"venue_id": "venue-a", "id": "dining"}, grants=[])
        self.assertEqual(result["reason"], "no_station_role_requirement")

    def test_missing_revoked_expired_or_disabled_grant_is_denied(self):
        cases = [
            ([], {"v1"}),
            ([{**self.grant, "revoked_at": self.now.isoformat()}], {"v1"}),
            ([{**self.grant, "expires_at": self.now.isoformat()}], {"v1"}),
            ([self.grant], {"v2"}),
            ([{**self.grant, "staff_id": "staff-other"}], {"v1"}),
            ([{**self.grant, "venue_id": "venue-other"}], {"v1"}),
        ]
        for grants, versions in cases:
            with self.subTest(grants=grants, versions=versions), self.assertRaises(PermissionError):
                self.check(grants=grants, enabled_permission_set_versions=versions)

    def test_cross_venue_station_or_membership_is_denied(self):
        with self.assertRaises(PermissionError):
            self.check(station={**self.station, "venue_id": "venue-b"})
        with self.assertRaises(PermissionError):
            self.check(membership={**self.membership, "venue_id": "venue-b"})
        with self.assertRaises(PermissionError):
            self.check(membership={**self.membership, "status": "inactive"})

    def test_invalid_policy_and_naive_time_fail_closed(self):
        with self.assertRaises(ValueError):
            self.check(station={**self.station, "required_role_codes": ["owner"]})
        with self.assertRaises(ValueError):
            self.check(as_of=datetime(2026, 12, 31, 12))
        with self.assertRaises(ValueError):
            self.check(station={**self.station, "required_role_codes": ["shift_lead", "shift_lead"]})


if __name__ == "__main__":
    unittest.main()
