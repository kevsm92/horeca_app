import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from backend.employee_shift_swap_apply_store import apply_approved_offer_from_server_clock


class ShiftSwapServerClockTests(unittest.TestCase):
    def call(self, **overrides):
        args = dict(
            db=object(), principal=object(), offer_id="offer-demo",
            week_start="2026-12-28", expected_roster_revision=3,
            event_id="event-demo",
        )
        args.update(overrides)
        return apply_approved_offer_from_server_clock(**args)

    @patch("backend.employee_shift_swap_apply_store.apply_approved_offer")
    def test_default_uses_aware_utc_server_clock(self, apply):
        before = datetime.now(timezone.utc)
        self.call()
        after = datetime.now(timezone.utc)
        applied_at = apply.call_args.kwargs["applied_at"]
        self.assertIsNotNone(applied_at.tzinfo)
        self.assertEqual(applied_at.utcoffset().total_seconds(), 0)
        self.assertGreaterEqual(applied_at, before)
        self.assertLessEqual(applied_at, after)

    @patch("backend.employee_shift_swap_apply_store.apply_approved_offer")
    def test_injected_clock_is_only_a_deterministic_test_seam(self, apply):
        fixed = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
        result = self.call(clock=lambda: fixed)
        self.assertEqual(apply.call_args.kwargs["applied_at"], fixed)
        self.assertIs(result, apply.return_value)

    def test_naive_clock_value_fails_closed_before_mutation(self):
        with patch("backend.employee_shift_swap_apply_store.apply_approved_offer") as apply:
            with self.assertRaisesRegex(ValueError, "timezone-aware"):
                self.call(clock=lambda: datetime(2026, 12, 28, 12))
            apply.assert_not_called()


if __name__ == "__main__":
    unittest.main()
