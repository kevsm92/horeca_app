from datetime import datetime, timezone
from horeca_ops import aggregate_operational_stats
NOW = datetime(2026, 12, 2, 14, 0, tzinfo=timezone.utc)
def test_clocked_in_is_not_inferred_from_schedule():
    s=aggregate_operational_stats(venue_id="venue-demo",generated_at=NOW,clocked_in_staff=[],scheduled_staff=["a","b","c"],upcoming_shifts=["d"],pending_requests=[],accepted_orders=[],open_kitchen_tickets=[],occupied_tables=[],captured_sales_cents=0,source_as_of=NOW)
    assert s.actual_clocked_in_staff.value==0 and s.scheduled_staff.value==3
def test_missing_source_is_not_zero():
    s=aggregate_operational_stats(venue_id="venue-demo",generated_at=NOW,clocked_in_staff=None,scheduled_staff=[],upcoming_shifts=[],pending_requests=None,accepted_orders=[],open_kitchen_tickets=None,occupied_tables=[],captured_sales_cents=None,source_as_of=None)
    assert s.actual_clocked_in_staff.status=="unavailable" and s.actual_clocked_in_staff.value is None
    assert s.pending_requests.status=="unavailable" and s.captured_sales_cents.status=="unavailable"
    assert s.scheduled_staff.value==0
def test_venue_id_and_integer_cents_are_preserved():
    s=aggregate_operational_stats(venue_id="venue-b",generated_at=NOW,clocked_in_staff=["worker"],scheduled_staff=["worker"],upcoming_shifts=[],pending_requests=[],accepted_orders=["order-1","order-2"],open_kitchen_tickets=["ticket-1"],occupied_tables=["table-1"],captured_sales_cents=12345,source_as_of=NOW)
    assert s.venue_id=="venue-b" and s.accepted_orders.value==2 and s.captured_sales_cents.value==12345 and isinstance(s.captured_sales_cents.value,int)
