import unittest
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from shift_swap_expiry import offer_is_expired


class ShiftSwapExpiryPredicateTests(unittest.TestCase):
    def test_before_deadline_is_not_expired_and_exact_deadline_is_expired(self):
        deadline = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
        self.assertFalse(offer_is_expired(
            status="pending_recipient", expires_at_utc=deadline,
            now=deadline - timedelta(microseconds=1)))
        self.assertTrue(offer_is_expired(
            status="pending_manager", expires_at_utc=deadline, now=deadline))

    def test_offset_equivalent_instants_have_identical_result(self):
        deadline = datetime(2027, 1, 2, 13, tzinfo=ZoneInfo("Europe/Brussels"))
        same_instant = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
        self.assertTrue(offer_is_expired(
            status="pending_manager", expires_at_utc=deadline, now=same_instant))

    def test_dst_fold_occurrences_are_compared_as_distinct_utc_instants(self):
        brussels = ZoneInfo("Europe/Brussels")
        first = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=0)
        second = datetime(2026, 10, 25, 2, 30, tzinfo=brussels, fold=1)
        self.assertNotEqual(first.astimezone(timezone.utc), second.astimezone(timezone.utc))
        self.assertFalse(offer_is_expired(
            status="pending_recipient", expires_at_utc=second, now=first))
        self.assertTrue(offer_is_expired(
            status="pending_recipient", expires_at_utc=first, now=second))

    def test_approved_or_terminal_offer_is_not_expired_by_this_policy(self):
        deadline = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
        for status in ("manager_approved_pending_roster_change", "roster_changed",
                       "declined", "withdrawn", "recipient_retracted", "manager_rejected",
                       "expired"):
            self.assertFalse(offer_is_expired(
                status=status, expires_at_utc=deadline,
                now=deadline + timedelta(days=1)))

    def test_unknown_status_and_naive_timestamps_fail_closed(self):
        aware = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
        with self.assertRaisesRegex(ValueError, "unknown"):
            offer_is_expired(status="mystery", expires_at_utc=aware, now=aware)
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            offer_is_expired(status="pending_recipient",
                             expires_at_utc=datetime(2027, 1, 2, 12), now=aware)
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            offer_is_expired(status="pending_manager",
                             expires_at_utc=aware, now=datetime(2027, 1, 2, 12))


if __name__ == "__main__":
    unittest.main()
