"""SQLite persistence for authenticated kiosk health heartbeats.

Domain/store only. The caller must authenticate the device through
kiosk_device_registry.authenticate_kiosk and pass that returned principal.
No HTTP endpoint, polling, attendance write, or employee telemetry is included.
"""
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

_HEALTH = frozenset({"healthy", "degraded"})
_DIAGNOSTICS = frozenset({None, "clock_skew", "storage_unavailable", "app_update_required"})


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()


def init_kiosk_heartbeat_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS kiosk_device_heartbeat (
        device_id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, last_sequence INTEGER,
        last_payload_digest TEXT, received_at_utc TEXT NOT NULL, observed_at_utc TEXT,
        client_version TEXT NOT NULL,
        health_state TEXT NOT NULL CHECK(health_state IN ('healthy','degraded')),
        diagnostic_code TEXT CHECK(diagnostic_code IS NULL OR diagnostic_code IN
          ('clock_skew','storage_unavailable','app_update_required')),
        FOREIGN KEY(device_id) REFERENCES kiosk_devices(device_id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS kiosk_heartbeat_receipts (
        receipt_id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, device_id TEXT NOT NULL,
        sequence INTEGER, payload_digest TEXT NOT NULL, received_at_utc TEXT NOT NULL,
        outcome TEXT NOT NULL CHECK(outcome IN ('accepted','duplicate')),
        FOREIGN KEY(device_id) REFERENCES kiosk_devices(device_id),
        UNIQUE(device_id, sequence))""")
    db.execute("""CREATE INDEX IF NOT EXISTS kiosk_heartbeat_receipts_device_time
        ON kiosk_heartbeat_receipts(venue_id, device_id, received_at_utc)""")


def record_kiosk_heartbeat(db, *, principal, received_at, observed_at=None,
                           sequence=None, client_version, health_state,
                           diagnostic_code=None):
    """Record heartbeat using server receipt time and registry-derived identity."""
    device_id = getattr(principal, "device_id", None)
    venue_id = getattr(principal, "venue_id", None)
    generation = getattr(principal, "generation", None)
    if not all(isinstance(v, str) and v.strip() for v in (device_id, venue_id)):
        raise PermissionError("authenticated kiosk principal required")
    if type(generation) is not int or generation < 1:
        raise PermissionError("valid kiosk credential generation required")
    received = _utc(received_at, "server received_at")
    observed = _utc(observed_at, "device observed_at") if observed_at is not None else None
    if sequence is not None and (type(sequence) is not int or sequence < 0):
        raise ValueError("sequence must be a non-negative integer")
    if not isinstance(client_version, str) or not client_version.strip() or len(client_version) > 40:
        raise ValueError("bounded client_version required")
    if health_state not in _HEALTH:
        raise ValueError("unsupported health_state")
    if diagnostic_code not in _DIAGNOSTICS:
        raise ValueError("unsupported diagnostic_code")
    payload = {"observed_at_utc": observed, "client_version": client_version.strip(),
               "health_state": health_state, "diagnostic_code": diagnostic_code}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT venue_id,enabled,generation FROM kiosk_devices
            WHERE device_id=?""", (device_id,)).fetchone()
        if row is None or row[0] != venue_id or row[1] != 1 or row[2] != generation:
            raise PermissionError("kiosk is unknown, revoked, or credential generation is stale")
        current = db.execute("""SELECT last_sequence,last_payload_digest
            FROM kiosk_device_heartbeat WHERE device_id=? AND venue_id=?""",
            (device_id, venue_id)).fetchone()
        if sequence is not None and current is not None and current[0] is not None:
            if sequence < current[0]:
                raise ValueError("heartbeat sequence regression")
            if sequence == current[0]:
                if digest != current[1]:
                    raise ValueError("heartbeat sequence payload conflict")
                return {"outcome": "duplicate", "device_id": device_id,
                        "venue_id": venue_id, "received_at_utc": received}
        db.execute("""INSERT INTO kiosk_heartbeat_receipts
            (receipt_id,venue_id,device_id,sequence,payload_digest,received_at_utc,outcome)
            VALUES (?,?,?,?,?,?,'accepted')""",
            (str(uuid4()), venue_id, device_id, sequence, digest, received))
        last_sequence = sequence if sequence is not None else (current[0] if current else None)
        last_digest = digest if sequence is not None else (current[1] if current else None)
        db.execute("""INSERT INTO kiosk_device_heartbeat
            (device_id,venue_id,last_sequence,last_payload_digest,received_at_utc,
             observed_at_utc,client_version,health_state,diagnostic_code)
            VALUES (?,?,?,?,?,?,?,?,?)
            ON CONFLICT(device_id) DO UPDATE SET
             venue_id=excluded.venue_id,last_sequence=excluded.last_sequence,
             last_payload_digest=excluded.last_payload_digest,
             received_at_utc=excluded.received_at_utc,observed_at_utc=excluded.observed_at_utc,
             client_version=excluded.client_version,health_state=excluded.health_state,
             diagnostic_code=excluded.diagnostic_code""",
            (device_id, venue_id, last_sequence, last_digest, received, observed,
             payload["client_version"], health_state, diagnostic_code))
    return {"outcome": "accepted", "device_id": device_id,
            "venue_id": venue_id, "received_at_utc": received}
