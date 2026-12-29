import unittest
from datetime import datetime, timezone

from backend.employee_shift_swap_expiry import shift_swap_offer_is_expired


class ShiftSwapOfferExpiryTests(unittest.TestCase):
    def test_before_deadline_is_not_expired(self):
        self.assertFalse(shift_swap_offer_is_expired(
            expires_at="2027-01-02T12:00:00Z",
            now=datetime(2027, 1, 2, 11, 59, 59, tzinfo=timezone.utc),
        ))

    def test_exact_deadline_is_expired(self):
        self.assertTrue(shift_swap_offer_is_expired(
            expires_at="2027-01-02T12:00:00Z",
            now="2027-01-02T12:00:00+00:00",
        ))

    def test_after_deadline_is_expired(self):
        self.assertTrue(shift_swap_offer_is_expired(
            expires_at=datetime(2027, 1, 2, 12, tzinfo=timezone.utc),
            now=datetime(2027, 1, 2, 12, 0, 1, tzinfo=timezone.utc),
        ))

    def test_offset_equivalent_instants_have_identical_result(self):
        self.assertTrue(shift_swap_offer_is_expired(
            expires_at="2026-10-25T02:30:00+02:00",
            now="2026-10-25T01:30:00+01:00",
        ))

    def test_dst_fold_occurrences_are_compared_as_distinct_instants(self):
        # The second 02:30 in Brussels is one hour later than the first.
        self.assertFalse(shift_swap_offer_is_expired(
            expires_at="2026-10-25T02:30:00+01:00",
            now="2026-10-25T02:30:00+02:00",
        ))
        self.assertTrue(shift_swap_offer_is_expired(
            expires_at="2026-10-25T02:30:00+02:00",
            now="2026-10-25T02:30:00+01:00",
        ))

    def test_naive_or_malformed_timestamps_fail_closed(self):
        for value in (datetime(2027, 1, 2, 12), "not-a-date", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    shift_swap_offer_is_expired(expires_at=value, now="2027-01-02T12:00:00Z")
        with self.assertRaisesRegex(ValueError, "now must be timezone-aware"):
            shift_swap_offer_is_expired(
                expires_at="2027-01-02T12:00:00Z",
                now=datetime(2027, 1, 2, 12),
            )


if __name__ == "__main__":
    unittest.main()
