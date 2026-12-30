import json
import sqlite3
from datetime import datetime
from staff_handover import Handover


def _principal(principal):
    if (not getattr(principal, "authenticated", False)
            or getattr(principal, "status", None) != "ACTIVE"):
        raise PermissionError("active authentication required")
    venue = getattr(principal, "venue_id", None)
    staff = getattr(principal, "staff_id", None)
    if not isinstance(venue, str) or not venue.strip() or not isinstance(staff, str) or not staff.strip():
        raise PermissionError("trusted venue and staff identity required")
    return venue, staff


def initialize(db):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("""CREATE TABLE IF NOT EXISTS staff_handovers (
        venue_id TEXT NOT NULL, handover_id TEXT NOT NULL, station_id TEXT NOT NULL,
        outgoing_staff_id TEXT NOT NULL, incoming_staff_id TEXT NOT NULL,
        outgoing_shift_id TEXT NOT NULL, incoming_shift_id TEXT NOT NULL,
        pending_task_ids_json TEXT NOT NULL, created_at TEXT NOT NULL,
        created_by_staff_id TEXT NOT NULL, PRIMARY KEY (venue_id, handover_id),
        CHECK(length(trim(venue_id)) > 0), CHECK(length(trim(handover_id)) > 0),
        CHECK(outgoing_staff_id <> incoming_staff_id))""")
    db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS uq_staff_handover_shift_pair
        ON staff_handovers(venue_id, station_id, outgoing_shift_id, incoming_shift_id)""")
    db.execute("""CREATE TABLE IF NOT EXISTS staff_handover_acknowledgements (
        event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
        venue_id TEXT NOT NULL, handover_id TEXT NOT NULL,
        incoming_staff_id TEXT NOT NULL, acknowledged_at TEXT NOT NULL,
        UNIQUE(venue_id, handover_id),
        FOREIGN KEY(venue_id, handover_id)
            REFERENCES staff_handovers(venue_id, handover_id) ON DELETE RESTRICT)""")
    for table in ("staff_handovers", "staff_handover_acknowledgements"):
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_update
            BEFORE UPDATE ON {table} BEGIN
            SELECT RAISE(ABORT, '{table} is append-only'); END""")
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_delete
            BEFORE DELETE ON {table} BEGIN
            SELECT RAISE(ABORT, '{table} is retained for audit'); END""")


def create_handover_record(db, *, principal, handover):
    venue, actor = _principal(principal)
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager role required")
    if not isinstance(handover, Handover) or handover.venue_id != venue:
        raise PermissionError("valid handover in trusted venue required")
    if handover.status != "pending" or handover.acknowledged_at is not None:
        raise ValueError("only a pending handover can be created")
    if (not isinstance(handover.created_at, datetime)
            or handover.created_at.tzinfo is None or handover.created_at.utcoffset() is None):
        raise ValueError("timezone-aware creation timestamp required")
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("""INSERT INTO staff_handovers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                   (venue, handover.id, handover.station_id, handover.outgoing_staff_id,
                    handover.incoming_staff_id, handover.outgoing_shift_id,
                    handover.incoming_shift_id,
                    json.dumps(list(handover.pending_task_ids), separators=(",", ":")),
                    handover.created_at.isoformat(), actor))
        db.commit()
    except sqlite3.IntegrityError as exc:
        db.rollback()
        raise ValueError("handover already exists or violates storage constraints") from exc
    except Exception:
        db.rollback()
        raise
    return handover.id


def acknowledge_handover_record(db, *, principal, venue_id, handover_id, acknowledged_at, event_id):
    venue, staff = _principal(principal)
    if venue != venue_id:
        raise PermissionError("venue scope mismatch")
    if not isinstance(handover_id, str) or not handover_id.strip() or not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("handover and event IDs required")
    if (not isinstance(acknowledged_at, datetime) or acknowledged_at.tzinfo is None
            or acknowledged_at.utcoffset() is None):
        raise ValueError("timezone-aware acknowledgement timestamp required")
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("SELECT incoming_staff_id, created_at FROM staff_handovers WHERE venue_id=? AND handover_id=?",
                         (venue, handover_id)).fetchone()
        if row is None:
            raise LookupError("handover not found")
        if staff != row[0]:
            raise PermissionError("named incoming staff member required")
        if acknowledged_at < datetime.fromisoformat(row[1]):
            raise ValueError("acknowledgement cannot precede handover")
        db.execute("INSERT INTO staff_handover_acknowledgements VALUES (?, ?, ?, ?, ?)",
                   (event_id, venue, handover_id, staff, acknowledged_at.isoformat()))
        db.commit()
    except sqlite3.IntegrityError as exc:
        db.rollback()
        raise ValueError("acknowledgement already recorded or event ID reused") from exc
    except Exception:
        db.rollback()
        raise
    return {"handover_id": handover_id, "status": "acknowledged",
            "acknowledged_at": acknowledged_at.isoformat()}


def read_handover_record(db, *, principal, venue_id, handover_id):
    trusted_venue, _ = _principal(principal)
    if trusted_venue != venue_id:
        raise PermissionError("venue scope mismatch")
    row = db.execute("""SELECT h.handover_id, h.station_id, h.outgoing_staff_id,
        h.incoming_staff_id, h.outgoing_shift_id, h.incoming_shift_id,
        h.pending_task_ids_json, h.created_at, h.created_by_staff_id, a.acknowledged_at
        FROM staff_handovers h LEFT JOIN staff_handover_acknowledgements a
        ON a.venue_id=h.venue_id AND a.handover_id=h.handover_id
        WHERE h.venue_id=? AND h.handover_id=?""", (trusted_venue, handover_id)).fetchone()
    if row is None:
        raise LookupError("handover not found")
    role = getattr(principal, "role", None)
    staff_id = getattr(principal, "staff_id", None)
    if role not in ("manager", "owner") and staff_id not in (row[2], row[3]):
        raise PermissionError("handover participant or manager access required")
    return {"handover_id": row[0], "station_id": row[1],
            "outgoing_staff_id": row[2], "incoming_staff_id": row[3],
            "outgoing_shift_id": row[4], "incoming_shift_id": row[5],
            "pending_task_ids": tuple(json.loads(row[6])), "created_at": row[7],
            "created_by_staff_id": row[8],
            "status": "acknowledged" if row[9] is not None else "pending",
            "acknowledged_at": row[9]}
