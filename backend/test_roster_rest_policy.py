import unittest
from datetime import date, datetime
from roster_rest_policy import RestPolicy


class RestPolicyTests(unittest.TestCase):
    def policy(self, **overrides):
        values = dict(policy_id="policy-1", venue_id="venue-a", minimum_rest_minutes=660,
                      effective_from=date(2026, 12, 1), effective_until=date(2027, 3, 31),
                      approved_by="fictional-manager", legal_basis_reference="validated-policy-record-1",
                      reviewed_on=date(2026, 11, 30))
        values.update(overrides)
        return RestPolicy(**values)

    def test_returns_provenance_and_advisory_only_flags(self):
        result = self.policy().advisory_config(venue_id="venue-a", service_date=date(2026, 12, 23))
        self.assertEqual(result["minimum_rest_minutes"], 660)
        self.assertEqual(result["approved_by"], "fictional-manager")
        self.assertTrue(result["advisory_only"])
        self.assertFalse(result["legal_compliance_determined"])

    def test_other_venue_is_not_applicable(self):
        self.assertIsNone(self.policy().advisory_config(venue_id="venue-b", service_date=date(2026, 12, 23)))

    def test_before_effective_date_is_not_applicable(self):
        self.assertIsNone(self.policy().advisory_config(venue_id="venue-a", service_date=date(2026, 11, 30)))

    def test_after_expiry_is_not_applicable(self):
        self.assertIsNone(self.policy().advisory_config(venue_id="venue-a", service_date=date(2027, 4, 1)))

    def test_effective_boundaries_are_inclusive(self):
        p = self.policy()
        self.assertTrue(p.applies_to(venue_id="venue-a", service_date=date(2026, 12, 1)))
        self.assertTrue(p.applies_to(venue_id="venue-a", service_date=date(2027, 3, 31)))

    def test_empty_approval_provenance_rejected(self):
        with self.assertRaises(ValueError):
            self.policy(approved_by=" ")

    def test_invalid_threshold_types_and_range_rejected(self):
        for value in (True, 0, 10081, 660.0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.policy(minimum_rest_minutes=value)

    def test_invalid_dates_and_review_after_effective_date_rejected(self):
        with self.assertRaises(ValueError):
            self.policy(effective_until=date(2026, 11, 30))
        with self.assertRaises(ValueError):
            self.policy(effective_from=datetime(2026, 12, 1))
        with self.assertRaises(ValueError):
            self.policy(reviewed_on=date(2026, 12, 2))


if __name__ == "__main__":
    unittest.main()
