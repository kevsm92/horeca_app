"""Offline kiosk attendance event store with idempotency and transactional state.

The kiosk principal and staff_active callback must be resolved by trusted
server-side device/identity services. This module is not an HTTP endpoint.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import sqlite3


EVENTS = {"clock_in", "clock_out", "break_start", "break_end"}
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class KioskPrincipal:
    venue_id: str
    device_id: str
    authenticated: bool
    enabled: bool = True
    generation: int = 0


class AttendanceConflict(ValueError):
    """The event is inconsistent with current attendance or replay payload."""


def _utc(value, name):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()


def init_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS kiosk_attendance_state (
        venue_id TEXT NOT NULL, staff_id TEXT NOT NULL,
        work_open INTEGER NOT NULL CHECK(work_open IN (0,1)),
        break_open INTEGER NOT NULL CHECK(break_open IN (0,1)),
        revision INTEGER NOT NULL CHECK(revision >= 0),
        PRIMARY KEY (venue_id, staff_id),
        CHECK(break_open <= work_open))""")
    db.execute("""CREATE TABLE IF NOT EXISTS kiosk_attendance_events (
        event_id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, device_id TEXT NOT NULL,
        staff_id TEXT NOT NULL, event_type TEXT NOT NULL CHECK(event_type IN
            ('clock_in','clock_out','break_start','break_end')),
        occurred_at TEXT NOT NULL, device_observed_at TEXT,
        idempotency_key TEXT NOT NULL, canonical_payload TEXT NOT NULL,
        recorded_at TEXT NOT NULL, source TEXT NOT NULL CHECK(source='venue_kiosk'),
        schema_version INTEGER NOT NULL,
        UNIQUE (venue_id, device_id, idempotency_key))""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS kiosk_events_no_update
        BEFORE UPDATE ON kiosk_attendance_events
        BEGIN SELECT RAISE(ABORT, 'attendance events are immutable'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS kiosk_events_no_delete
        BEFORE DELETE ON kiosk_attendance_events
        BEGIN SELECT RAISE(ABORT, 'attendance events are immutable'); END""")


def record_kiosk_event(db, *, kiosk, staff_id, event_type, idempotency_key,
                       server_now, staff_active, device_observed_at=None,
                       principal_revalidator=None):
    """Record one trusted kiosk event; exact retries return the original event."""
    if (not isinstance(kiosk, KioskPrincipal) or not kiosk.authenticated
            or not kiosk.enabled or not kiosk.venue_id or not kiosk.device_id):
        raise PermissionError("active authenticated kiosk required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise ValueError("staff_id required")
    if event_type not in EVENTS:
        raise ValueError("unsupported attendance event type")
    if not isinstance(idempotency_key, str) or not idempotency_key.strip():
        raise ValueError("idempotency_key required")
    occurred_at = _utc(server_now, "server_now")
    observed = None if device_observed_at is None else _utc(device_observed_at, "device_observed_at")
    if not callable(staff_active):
        raise PermissionError("active staff membership required at kiosk venue")

    payload = json.dumps(
        {"staff_id": staff_id, "event_type": event_type,
         "device_observed_at": observed},
        sort_keys=True, separators=(",", ":"),
    )
    # The database uniqueness scope is (venue, device, idempotency key).
    # Encode that same tuple injectively in the global primary key; device IDs
    # are not assumed globally unique across venues.
    event_id = json.dumps(
        [kiosk.venue_id, kiosk.device_id, idempotency_key],
        ensure_ascii=False, separators=(",", ":"),
    )
    with db:
        db.execute("BEGIN IMMEDIATE")
        # Revalidate the registry principal while holding the same write lock
        # as the attendance append; rotation/revocation cannot race this write.
        if principal_revalidator is not None:
            if not callable(principal_revalidator) or not principal_revalidator(db, kiosk):
                raise PermissionError("active kiosk device required")
        # Membership must be revalidated under the same write transaction as
        # replay lookup and append. A preflight-only check can race offboarding.
        if not staff_active(kiosk.venue_id, staff_id):
            raise PermissionError("active staff membership required at kiosk venue")
        prior = db.execute("""SELECT event_id,canonical_payload FROM kiosk_attendance_events
            WHERE venue_id=? AND device_id=? AND idempotency_key=?""",
            (kiosk.venue_id, kiosk.device_id, idempotency_key)).fetchone()
        if prior:
            if prior[1] != payload:
                raise AttendanceConflict("idempotency key reused with different payload")
            return db.execute("""SELECT event_id,venue_id,device_id,staff_id,event_type,
                occurred_at,device_observed_at,idempotency_key,recorded_at,source,schema_version
                FROM kiosk_attendance_events WHERE event_id=?""", (prior[0],)).fetchone()

        row = db.execute("""SELECT work_open,break_open,revision
            FROM kiosk_attendance_state WHERE venue_id=? AND staff_id=?""",
            (kiosk.venue_id, staff_id)).fetchone()
        work_open, break_open, revision = row if row else (0, 0, 0)
        valid = (
            (event_type == "clock_in" and not work_open and not break_open)
            or (event_type == "break_start" and work_open and not break_open)
            or (event_type == "break_end" and work_open and break_open)
            or (event_type == "clock_out" and work_open and not break_open)
        )
        if not valid:
            raise AttendanceConflict("attendance transition conflicts with current state")

        next_work = 1 if event_type in {"clock_in", "break_start", "break_end"} else 0
        next_break = 1 if event_type == "break_start" else 0
        new_revision = revision + 1
        db.execute("""INSERT INTO kiosk_attendance_events
            (event_id,venue_id,device_id,staff_id,event_type,occurred_at,
             device_observed_at,idempotency_key,canonical_payload,recorded_at,source,schema_version)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (event_id,kiosk.venue_id,kiosk.device_id,staff_id,event_type,
             occurred_at,observed,idempotency_key,payload,occurred_at,
             "venue_kiosk",SCHEMA_VERSION))
        db.execute("""INSERT INTO kiosk_attendance_state
            (venue_id,staff_id,work_open,break_open,revision) VALUES (?,?,?,?,?)
            ON CONFLICT(venue_id,staff_id) DO UPDATE SET
            work_open=excluded.work_open,break_open=excluded.break_open,
            revision=excluded.revision""",
            (kiosk.venue_id,staff_id,next_work,next_break,new_revision))
        return db.execute("""SELECT event_id,venue_id,device_id,staff_id,event_type,
            occurred_at,device_observed_at,idempotency_key,recorded_at,source,schema_version
            FROM kiosk_attendance_events WHERE event_id=?""", (event_id,)).fetchone()


def read_attendance_state(db, *, kiosk, staff_id, staff_active):
    """Return a kiosk-safe state projection for an active same-venue employee."""
    if (not isinstance(kiosk, KioskPrincipal) or not kiosk.authenticated
            or not kiosk.enabled or not kiosk.venue_id or not kiosk.device_id):
        raise PermissionError("active authenticated kiosk required")
    if not callable(staff_active) or not staff_active(kiosk.venue_id, staff_id):
        raise PermissionError("active staff membership required at kiosk venue")
    row = db.execute("""SELECT work_open,break_open,revision FROM kiosk_attendance_state
        WHERE venue_id=? AND staff_id=?""", (kiosk.venue_id,staff_id)).fetchone()
    if row is None:
        return {"work_open":False,"break_open":False,"revision":0}
    return {"work_open":bool(row[0]),"break_open":bool(row[1]),"revision":row[2]}
