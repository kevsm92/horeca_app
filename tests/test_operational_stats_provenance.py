from datetime import datetime, timezone

from horeca_ops import aggregate_operational_stats


def test_available_dashboard_metrics_preserve_source_and_as_of_timestamp():
    generated = datetime(2026, 12, 6, 6, 30, tzinfo=timezone.utc)
    source_as_of = datetime(2026, 12, 6, 6, 25, tzinfo=timezone.utc)
    stats = aggregate_operational_stats(
        venue_id="venue-synthetic-a",
        generated_at=generated,
        clocked_in_staff=["worker-1"],
        scheduled_staff=["worker-1", "worker-2"],
        upcoming_shifts=[],
        pending_requests=[],
        accepted_orders=["order-1"],
        open_kitchen_tickets=["ticket-1"],
        occupied_tables=[],
        captured_sales_cents=0,
        source="synthetic-fixture",
        source_as_of=source_as_of,
    )
    metrics = [
        stats.actual_clocked_in_staff, stats.scheduled_staff,
        stats.upcoming_shifts, stats.pending_requests, stats.accepted_orders,
        stats.open_kitchen_tickets, stats.occupied_tables, stats.captured_sales_cents,
    ]
    assert stats.generated_at == generated
    assert all(metric.status == "available" for metric in metrics)
    assert all(metric.source == "synthetic-fixture" for metric in metrics)
    assert all(metric.as_of == source_as_of for metric in metrics)
    assert stats.captured_sales_cents.value == 0  # zero is not unavailable


def test_unavailable_dashboard_source_does_not_inherit_a_freshness_timestamp():
    now = datetime(2026, 12, 6, 6, 30, tzinfo=timezone.utc)
    stats = aggregate_operational_stats(
        venue_id="venue-synthetic-a", generated_at=now,
        clocked_in_staff=None, scheduled_staff=[], upcoming_shifts=[],
        pending_requests=[], accepted_orders=[], open_kitchen_tickets=[],
        occupied_tables=[], captured_sales_cents=None,
        source="synthetic-fixture", source_as_of=now,
    )
    assert stats.actual_clocked_in_staff.value is None
    assert stats.actual_clocked_in_staff.status == "unavailable"
    assert stats.actual_clocked_in_staff.as_of is None
    assert stats.captured_sales_cents.value is None
    assert stats.captured_sales_cents.status == "unavailable"
    assert stats.captured_sales_cents.as_of is None
