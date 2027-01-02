import json
from datetime import datetime, timezone

from horeca_ops import aggregate_operational_stats
from horeca_ops.serialization import SCHEMA_VERSION, operational_stats_payload


def test_v1_payload_preserves_zero_and_unavailable_as_distinct_states():
    now = datetime(2026, 12, 12, 19, 0, tzinfo=timezone.utc)
    stats = aggregate_operational_stats(
        venue_id="venue-demo",
        generated_at=now,
        clocked_in_staff=[],
        scheduled_staff=["worker-1"],
        upcoming_shifts=None,
        pending_requests=[],
        accepted_orders=None,
        open_kitchen_tickets=[],
        occupied_tables=None,
        captured_sales_cents=0,
        source_as_of=now,
    )

    payload = operational_stats_payload(stats)
    assert payload["schema_version"] == SCHEMA_VERSION == "1"
    assert payload["venue_id"] == "venue-demo"
    assert payload["generated_at"] == "2026-12-12T19:00:00+00:00"
    metrics = payload["metrics"]
    assert metrics["actual_clocked_in_staff"]["value"] == 0
    assert metrics["actual_clocked_in_staff"]["status"] == "available"
    assert metrics["upcoming_shifts"]["value"] is None
    assert metrics["upcoming_shifts"]["status"] == "unavailable"
    assert metrics["accepted_orders"]["value"] is None
    assert metrics["captured_sales_cents"]["value"] == 0
    assert metrics["captured_sales_cents"]["status"] == "available"
    assert metrics["captured_sales_cents"]["as_of"] == now.isoformat()
    json.dumps(payload)


def test_v1_payload_contains_only_the_documented_manager_metrics():
    now = datetime(2026, 12, 12, 19, 0, tzinfo=timezone.utc)
    stats = aggregate_operational_stats(
        venue_id="venue-demo",
        generated_at=now,
        clocked_in_staff=[],
        scheduled_staff=[],
        upcoming_shifts=[],
        pending_requests=[],
        accepted_orders=[],
        open_kitchen_tickets=[],
        occupied_tables=[],
        captured_sales_cents=0,
    )
    payload = operational_stats_payload(stats)
    assert set(payload) == {"schema_version", "venue_id", "generated_at", "metrics"}
    assert set(payload["metrics"]) == {
        "actual_clocked_in_staff", "scheduled_staff", "upcoming_shifts",
        "pending_requests", "accepted_orders", "open_kitchen_tickets",
        "occupied_tables", "captured_sales_cents",
    }
