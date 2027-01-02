from datetime import datetime, timedelta, timezone
import pytest
from horeca_ops import aggregate_operational_stats
NOW = datetime(2026, 12, 2, 14, 0, tzinfo=timezone.utc)

def args(**overrides):
    values = dict(venue_id="venue-demo", generated_at=NOW, clocked_in_staff=[], scheduled_staff=[], upcoming_shifts=[], pending_requests=[], accepted_orders=[], open_kitchen_tickets=[], occupied_tables=[], captured_sales_cents=0, source_as_of=NOW)
    values.update(overrides)
    return values

def test_clocked_in_is_not_inferred_from_schedule():
    s = aggregate_operational_stats(**args(clocked_in_staff=[], scheduled_staff=["a", "b", "c"], upcoming_shifts=["d"]))
    assert s.actual_clocked_in_staff.value == 0 and s.scheduled_staff.value == 3

def test_missing_source_is_not_zero():
    s = aggregate_operational_stats(**args(clocked_in_staff=None, pending_requests=None, open_kitchen_tickets=None, captured_sales_cents=None, source_as_of=None))
    assert s.actual_clocked_in_staff.status == "unavailable" and s.actual_clocked_in_staff.value is None
    assert s.pending_requests.status == "unavailable" and s.captured_sales_cents.status == "unavailable"
    assert s.scheduled_staff.value == 0

def test_venue_id_and_integer_cents_are_preserved():
    s = aggregate_operational_stats(**args(venue_id="venue-b", clocked_in_staff=["worker"], scheduled_staff=["worker"], accepted_orders=["order-1", "order-2"], open_kitchen_tickets=["ticket-1"], occupied_tables=["table-1"], captured_sales_cents=12345))
    assert s.venue_id == "venue-b" and s.accepted_orders.value == 2 and s.captured_sales_cents.value == 12345 and isinstance(s.captured_sales_cents.value, int)

def test_rejects_naive_generated_timestamp():
    with pytest.raises(ValueError, match="generated_at must be timezone-aware"):
        aggregate_operational_stats(**args(generated_at=datetime(2026, 12, 2, 14)))

def test_rejects_naive_source_timestamp():
    with pytest.raises(ValueError, match="source_as_of must be timezone-aware"):
        aggregate_operational_stats(**args(source_as_of=datetime(2026, 12, 2, 14)))

@pytest.mark.parametrize("value", [-1, 1.5, True])
def test_rejects_invalid_captured_sales(value):
    with pytest.raises(ValueError, match="captured_sales_cents must be a non-negative integer"):
        aggregate_operational_stats(**args(captured_sales_cents=value))

def test_accepts_zero_and_integer_cents():
    assert aggregate_operational_stats(**args(captured_sales_cents=0)).captured_sales_cents.value == 0
    assert aggregate_operational_stats(**args(captured_sales_cents=12345)).captured_sales_cents.value == 12345

@pytest.mark.parametrize("venue_id", ["", "   ", None, 42])
def test_rejects_missing_or_invalid_venue_scope(venue_id):
    with pytest.raises(ValueError, match="venue_id must be a non-empty string"):
        aggregate_operational_stats(**args(venue_id=venue_id))

def test_stale_source_is_explicit_when_caller_configures_threshold():
    old = NOW - timedelta(minutes=6)
    s = aggregate_operational_stats(**args(source_as_of=old, stale_after=timedelta(minutes=5)))
    assert s.accepted_orders.status == "stale"
    assert s.accepted_orders.value == 0
    assert s.accepted_orders.as_of == old

def test_fresh_source_remains_available_at_threshold_boundary():
    old = NOW - timedelta(minutes=5)
    s = aggregate_operational_stats(**args(source_as_of=old, stale_after=timedelta(minutes=5)))
    assert s.accepted_orders.status == "mock"

def test_unavailable_source_stays_unavailable_even_with_freshness_policy():
    s = aggregate_operational_stats(**args(accepted_orders=None, source_as_of=None, stale_after=timedelta(minutes=5)))
    assert s.accepted_orders.status == "unavailable" and s.accepted_orders.value is None

def test_rejects_future_source_timestamp():
    with pytest.raises(ValueError, match="source_as_of must not be later than generated_at"):
        aggregate_operational_stats(**args(source_as_of=NOW + timedelta(seconds=1)))

@pytest.mark.parametrize("threshold", [timedelta(seconds=-1), "5 minutes"])
def test_rejects_invalid_freshness_threshold(threshold):
    with pytest.raises(ValueError, match="stale_after must be a non-negative timedelta or None"):
        aggregate_operational_stats(**args(stale_after=threshold))

def test_synthetic_source_is_explicitly_mock_not_live():
    s = aggregate_operational_stats(**args(source="synthetic"))
    assert s.accepted_orders.status == "mock"
    assert s.accepted_orders.source == "synthetic"

def test_non_synthetic_source_remains_available():
    s = aggregate_operational_stats(**args(source="verified-adapter"))
    assert s.accepted_orders.status == "available"

def test_stale_synthetic_data_remains_stale_not_mock_or_live():
    s = aggregate_operational_stats(**args(source="synthetic", source_as_of=NOW - timedelta(minutes=6), stale_after=timedelta(minutes=5)))
    assert s.accepted_orders.status == "stale"
    assert s.accepted_orders.source == "synthetic"

from horeca_ops import ShiftCoverageRecord
def _coverage_shift(staff, station, venue="venue-demo", **overrides):
    values = dict(staff_id=staff, venue_id=venue, station_id=station,
                  starts_at=NOW-timedelta(hours=1), ends_at=NOW+timedelta(hours=1))
    values.update(overrides)
    return ShiftCoverageRecord(**values)

def test_station_coverage_is_exposed_with_distinct_scheduled_and_present_counts():
    s = aggregate_operational_stats(**args(station_coverage_records=[
        _coverage_shift("a", "kitchen", clocked_in_at=NOW-timedelta(minutes=10)),
        _coverage_shift("b", "kitchen"),
        _coverage_shift("c", "bar", venue="other-venue"),
    ]))
    assert s.station_coverage is not None
    assert [(x.station_id, x.scheduled_staff, x.actually_present_staff)
            for x in s.station_coverage] == [("kitchen", 2, 1)]

def test_missing_station_coverage_source_is_not_reported_as_zero():
    assert aggregate_operational_stats(**args()).station_coverage is None

def test_explicit_empty_station_coverage_source_is_zero():
    assert aggregate_operational_stats(**args(station_coverage_records=[])).station_coverage == ()
