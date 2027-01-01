import unittest

from roster_eligibility import StationRoleGrant, validate_roster_assignment


class RosterEligibilityTests(unittest.TestCase):
    def setUp(self):
        self.grants = {StationRoleGrant("v1", "s1", "server", "floor")}

    def test_exact_venue_staff_role_station_grant_is_accepted(self):
        validate_roster_assignment(venue_id="v1", staff_id="s1", role="server",
                                   station="floor", trusted_grants=self.grants)

    def test_missing_or_mismatched_role_station_is_rejected(self):
        for role, station in (("cook", "floor"), ("server", "bar")):
            with self.subTest(role=role, station=station):
                with self.assertRaises(PermissionError):
                    validate_roster_assignment(venue_id="v1", staff_id="s1", role=role,
                                               station=station, trusted_grants=self.grants)

    def test_unknown_staff_is_rejected(self):
        with self.assertRaises(PermissionError):
            validate_roster_assignment(venue_id="v1", staff_id="s2", role="server",
                                       station="floor", trusted_grants=self.grants)

    def test_cross_venue_grants_fail_closed(self):
        grants = self.grants | {StationRoleGrant("v2", "s2", "cook", "kitchen")}
        with self.assertRaises(PermissionError):
            validate_roster_assignment(venue_id="v1", staff_id="s1", role="server",
                                       station="floor", trusted_grants=grants)

    def test_client_list_is_not_trusted_grant_set(self):
        with self.assertRaises(TypeError):
            validate_roster_assignment(venue_id="v1", staff_id="s1", role="server",
                                       station="floor", trusted_grants=list(self.grants))

    def test_blank_assignment_fields_rejected(self):
        with self.assertRaises(ValueError):
            validate_roster_assignment(venue_id="v1", staff_id="s1", role=" ",
                                       station="floor", trusted_grants=self.grants)


if __name__ == "__main__":
    unittest.main()
