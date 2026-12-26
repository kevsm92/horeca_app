"""Versioned JSON representation for manager operational statistics.

This is a serialization boundary only; it does not authenticate callers, resolve
venue scope, or expose an HTTP endpoint.
"""
from __future__ import annotations

from .operational_stats import Metric, OperationalStats

SCHEMA_VERSION = "1"


def _metric_payload(metric: Metric) -> dict[str, object]:
    return {
        "value": metric.value,
        "status": metric.status,
        "source": metric.source,
        "as_of": metric.as_of.isoformat() if metric.as_of is not None else None,
    }


def operational_stats_payload(stats: OperationalStats) -> dict[str, object]:
    """Return a stable, JSON-compatible v1 payload without inventing missing data."""
    return {
        "schema_version": SCHEMA_VERSION,
        "venue_id": stats.venue_id,
        "generated_at": stats.generated_at.isoformat(),
        "metrics": {
            "actual_clocked_in_staff": _metric_payload(stats.actual_clocked_in_staff),
            "scheduled_staff": _metric_payload(stats.scheduled_staff),
            "upcoming_shifts": _metric_payload(stats.upcoming_shifts),
            "pending_requests": _metric_payload(stats.pending_requests),
            "accepted_orders": _metric_payload(stats.accepted_orders),
            "open_kitchen_tickets": _metric_payload(stats.open_kitchen_tickets),
            "occupied_tables": _metric_payload(stats.occupied_tables),
            "captured_sales_cents": _metric_payload(stats.captured_sales_cents),
        },
    }
