"""Focused contract tests for the manager operational-statistics projection.

Synthetic-only: these tests exercise the offline aggregation boundary, not a
live API, database adapter, attendance system, or authorization layer.
"""
import unittest
from datetime import datetime, timezone

from horeca_ops.operational_stats import aggregate_operational_stats


NOW = datetime(2026, 12, 6, 13, 0, tzinfo=timezone.utc)


class OperationalStatsProjectionTests(unittest.TestCase):
    def test_actual_attendance_is_not_inferred_from_scheduled_staff(self):
        result = aggregate_operational_stats(
            venue_id="fictional-venue-a",
            generated_at=NOW,
            clocked_in_staff=[],
            scheduled_staff=["staff-a", "staff-b"],
            upcoming_shifts=["shift-c"],
            pending_requests=None,
            accepted_orders=[object(), object()],
            open_kitchen_tickets=[],
            occupied_tables=None,
            captured_sales_cents=None,
            source="synthetic",
            source_as_of=NOW,
        )
        self.assertEqual(result.actual_clocked_in_staff.value, 0)
        self.assertEqual(result.actual_clocked_in_staff.status, "available")
        self.assertEqual(result.scheduled_staff.value, 2)
        self.assertEqual(result.upcoming_shifts.value, 1)
        self.assertEqual(result.accepted_orders.value, 2)

    def test_unavailable_sources_remain_distinct_from_zero(self):
        result = aggregate_operational_stats(
            venue_id="fictional-venue-a",
            generated_at=NOW,
            clocked_in_staff=None,
            scheduled_staff=[],
            upcoming_shifts=[],
            pending_requests=None,
            accepted_orders=None,
            open_kitchen_tickets=None,
            occupied_tables=None,
            captured_sales_cents=None,
            source="synthetic",
        )
        self.assertEqual(result.scheduled_staff.value, 0)
        self.assertEqual(result.scheduled_staff.status, "available")
        self.assertIsNone(result.actual_clocked_in_staff.value)
        self.assertEqual(result.actual_clocked_in_staff.status, "unavailable")
        self.assertIsNone(result.captured_sales_cents.value)
        self.assertEqual(result.captured_sales_cents.status, "unavailable")

    def test_generated_and_source_timestamps_are_preserved(self):
        observed = datetime(2026, 12, 6, 12, 59, tzinfo=timezone.utc)
        result = aggregate_operational_stats(
            venue_id="fictional-venue-a",
            generated_at=NOW,
            clocked_in_staff=[],
            scheduled_staff=[],
            upcoming_shifts=[],
            pending_requests=[],
            accepted_orders=[],
            open_kitchen_tickets=[],
            occupied_tables=[],
            captured_sales_cents=0,
            source="synthetic",
            source_as_of=observed,
        )
        self.assertEqual(result.generated_at, NOW)
        self.assertEqual(result.captured_sales_cents.value, 0)
        self.assertEqual(result.captured_sales_cents.as_of, observed)


if __name__ == "__main__":
    unittest.main()
