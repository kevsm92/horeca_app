"""Safe bridge from one allowlisted SQLite outbox row to an offline adapter.

This is a mapper/dispatch seam only: callers still own durable leasing, fencing,
authenticated venue resolution and transaction boundaries. No network I/O exists.
"""
import json

from offline_adapter import EventEnvelope, VenueScopeError

_ALLOWED_EVENT_TYPES = frozenset({"operational.check_due.v1"})


def dispatch_outbox_record(adapter, record, *, authorized_venue_id):
    """Pass one claimed outbox record to an explicitly configured local adapter."""
    required = (
        "event_id", "venue_id", "event_type", "event_version", "aggregate_id",
        "aggregate_revision", "payload_json", "created_at_utc",
    )
    if not isinstance(record, dict) or any(key not in record for key in required):
        raise ValueError("incomplete outbox record")
    if record["event_type"] not in _ALLOWED_EVENT_TYPES:
        raise ValueError("outbox event type is not enabled for adapter dispatch")
    if record["venue_id"] != authorized_venue_id:
        raise VenueScopeError("outbox venue does not match trusted service context")
    if type(record["event_version"]) is not int or record["event_version"] != 1:
        raise ValueError("unsupported outbox schema version")
    if type(record["aggregate_revision"]) is not int or record["aggregate_revision"] < 1:
        raise ValueError("invalid aggregate revision")
    try:
        payload = json.loads(record["payload_json"])
    except (TypeError, ValueError):
        raise ValueError("outbox payload is not valid JSON")
    if not isinstance(payload, dict):
        raise ValueError("outbox payload must be an object")

    envelope = EventEnvelope(
        event_id=record["event_id"],
        event_type=record["event_type"],
        schema_version=record["event_version"],
        venue_id=record["venue_id"],
        occurred_at=record["created_at_utc"],
        aggregate_type="operational_check",
        aggregate_id=record["aggregate_id"],
        aggregate_version=record["aggregate_revision"],
        payload=payload,
        correlation_id=record["event_id"],
    )
    return adapter.execute(
        record["event_type"], envelope,
        idempotency_key=record["event_id"],
        authorized_venue_id=authorized_venue_id,
    )
