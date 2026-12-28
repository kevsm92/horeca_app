from datetime import datetime, timedelta, timezone
from horeca_ops import aggregate_operational_stats

NOW = datetime(2026, 12, 2, 14, 0, tzinfo=timezone.utc)

def args(**overrides):
    values = dict(venue_id="venue-demo", generated_at=NOW, clocked_in_staff=[], scheduled_staff=[], upcoming_shifts=[], pending_requests=[], accepted_orders=[], open_kitchen_tickets=[], occupied_tables=[], captured_sales_cents=0, source_as_of=NOW)
    values.update(overrides)
    return values

def test_synthetic_source_is_explicitly_mock_not_live():
    stats = aggregate_operational_stats(**args(source="synthetic"))
    assert stats.accepted_orders.status == "mock"
    assert stats.accepted_orders.source == "synthetic"

def test_non_synthetic_source_is_available():
    stats = aggregate_operational_stats(**args(source="verified-adapter"))
    assert stats.accepted_orders.status == "available"

def test_stale_synthetic_data_remains_stale_and_identifies_source():
    stats = aggregate_operational_stats(**args(source="synthetic", source_as_of=NOW - timedelta(minutes=6), stale_after=timedelta(minutes=5)))
    assert stats.accepted_orders.status == "stale"
    assert stats.accepted_orders.source == "synthetic"
