"""Deterministic in-process integration adapter; deliberately no network transport."""
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import FrozenSet


@dataclass(frozen=True)
class EventEnvelope:
    event_id: str
    event_type: str
    schema_version: int
    venue_id: str
    occurred_at: str
    aggregate_type: str
    aggregate_id: str
    aggregate_version: int
    payload: dict
    correlation_id: str


@dataclass(frozen=True)
class AdapterResult:
    status: str
    diagnostic_code: str


class IdempotencyConflict(ValueError):
    pass


class VenueScopeError(PermissionError):
    pass


class OfflineFakeAdapter:
    """Captures explicitly supported commands in memory, never performs I/O."""

    provider_key = "offline.fake.v1"

    def __init__(self, *, venue_id: str, supported_operations: FrozenSet[str] = frozenset()):
        if not isinstance(venue_id, str) or not venue_id.strip():
            raise ValueError("trusted venue_id is required")
        self._venue_id = venue_id
        self._supported = frozenset(supported_operations)
        self._outcomes = {}
        self._captured = []

    def capabilities(self):
        return self._supported

    def health(self):
        return {"status": "available", "checked_at": None, "diagnostic_code": "IN_PROCESS_ONLY"}

    @staticmethod
    def _validate(envelope):
        if not isinstance(envelope, EventEnvelope):
            raise TypeError("validated EventEnvelope required")
        for field in ("event_id", "event_type", "venue_id", "aggregate_type",
                      "aggregate_id", "correlation_id", "occurred_at"):
            value = getattr(envelope, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(field + " is required")
        for field in ("schema_version", "aggregate_version"):
            value = getattr(envelope, field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(field + " must be a positive integer")
        if not isinstance(envelope.payload, dict):
            raise ValueError("payload must be an object")
        forbidden = {"password", "token", "authorization", "payment_card", "secret"}

        def inspect(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    if not isinstance(key, str):
                        raise ValueError("payload object keys must be strings")
                    if key.lower() in forbidden:
                        raise ValueError("sensitive fields are not permitted in event payload")
                    inspect(child)
            elif isinstance(value, list):
                for child in value:
                    inspect(child)
            elif value is None or isinstance(value, (str, bool, int)):
                return
            elif isinstance(value, float):
                if not __import__("math").isfinite(value):
                    raise ValueError("payload numbers must be finite")
            else:
                raise ValueError("payload must contain JSON-compatible values only")

        inspect(envelope.payload)
        try:
            json.dumps(envelope.payload, allow_nan=False)
        except (TypeError, ValueError):
            raise ValueError("payload must contain JSON-compatible values only")

    def execute(self, operation, envelope, *, idempotency_key, authorized_venue_id):
        self._validate(envelope)
        if authorized_venue_id != self._venue_id or envelope.venue_id != self._venue_id:
            raise VenueScopeError("adapter venue scope mismatch")
        if not isinstance(operation, str) or not operation:
            raise ValueError("operation is required")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        if operation not in self._supported:
            return AdapterResult("unsupported", "CAPABILITY_NOT_ENABLED")
        canonical = json.dumps({
            "operation": operation, "event_id": envelope.event_id,
            "event_type": envelope.event_type, "schema_version": envelope.schema_version,
            "venue_id": envelope.venue_id, "occurred_at": envelope.occurred_at,
            "aggregate_type": envelope.aggregate_type, "aggregate_id": envelope.aggregate_id,
            "aggregate_version": envelope.aggregate_version, "payload": envelope.payload,
            "correlation_id": envelope.correlation_id,
        }, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = sha256(canonical.encode("utf-8")).hexdigest()
        key = (self._venue_id, self.provider_key, operation, idempotency_key)
        previous = self._outcomes.get(key)
        if previous:
            if previous[0] != digest:
                raise IdempotencyConflict("idempotency key reused with different payload")
            return previous[1]
        result = AdapterResult("accepted", "CAPTURED_IN_LOCAL_SINK")
        self._outcomes[key] = (digest, result)
        self._captured.append((key, envelope.event_id))
        return result

    def verify(self, external_reference):
        return {"status": "unknown", "diagnostic_code": "NO_EXTERNAL_SYSTEM"}

    def close(self):
        return None

    @property
    def captured_count(self):
        return len(self._captured)
