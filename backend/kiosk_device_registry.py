"""Venue-scoped kiosk device enrollment and credential lifecycle.

This is an offline domain/store component, not an HTTP endpoint. The caller
must supply a trusted manager identity and authorization callback. Raw device
credentials are returned only at enrollment/rotation and are never persisted.
"""
from dataclasses import dataclass
import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True)
class KioskCredential:
    device_id: str
    venue_id: str
    credential: str
    generation: int


@dataclass(frozen=True)
class AuthenticatedKiosk:
    device_id: str
    venue_id: str
    generation: int


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} required")
    return value.strip()


def init_kiosk_device_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS kiosk_devices (
        device_id TEXT PRIMARY KEY,
        venue_id TEXT NOT NULL,
        credential_digest TEXT NOT NULL,
        enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
        generation INTEGER NOT NULL CHECK(generation >= 1),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""")
    db.execute("""CREATE INDEX IF NOT EXISTS kiosk_devices_venue
        ON kiosk_devices(venue_id, enabled)""")
    db.execute("""CREATE TABLE IF NOT EXISTS kiosk_device_audit (
        audit_id TEXT PRIMARY KEY,
        venue_id TEXT NOT NULL,
        device_id TEXT NOT NULL,
        actor_id TEXT NOT NULL,
        action TEXT NOT NULL CHECK(action IN ('enrolled','rotated','revoked')),
        generation INTEGER NOT NULL,
        occurred_at TEXT NOT NULL
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS kiosk_device_audit_no_update
        BEFORE UPDATE ON kiosk_device_audit
        BEGIN SELECT RAISE(ABORT, 'kiosk device audit is immutable'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS kiosk_device_audit_no_delete
        BEFORE DELETE ON kiosk_device_audit
        BEGIN SELECT RAISE(ABORT, 'kiosk device audit is immutable'); END""")


def _authorize(manager_id, venue_id, can_manage_kiosk):
    actor = _required(manager_id, "manager_id")
    venue = _required(venue_id, "venue_id")
    if not callable(can_manage_kiosk) or not can_manage_kiosk(actor, venue):
        raise PermissionError("venue kiosk-management permission required")
    return actor, venue


def _audit(db, venue, device, actor, action, generation, now):
    db.execute("""INSERT INTO kiosk_device_audit
        (audit_id,venue_id,device_id,actor_id,action,generation,occurred_at)
        VALUES (?,?,?,?,?,?,?)""",
        (str(uuid4()), venue, device, actor, action, generation, now))


def enroll_kiosk(db, *, manager_id, venue_id, can_manage_kiosk, now):
    """Create one venue-bound device and return its secret exactly once."""
    actor, venue = _authorize(manager_id, venue_id, can_manage_kiosk)
    stamp = _utc(now)
    device_id = str(uuid4())
    credential = secrets.token_urlsafe(32)
    digest = hashlib.sha256(credential.encode("utf-8")).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""INSERT INTO kiosk_devices
            (device_id,venue_id,credential_digest,enabled,generation,created_at,updated_at)
            VALUES (?,?,?,1,1,?,?)""", (device_id, venue, digest, stamp, stamp))
        _audit(db, venue, device_id, actor, "enrolled", 1, stamp)
    return KioskCredential(device_id, venue, credential, 1)


def authenticate_kiosk(db, *, device_id, credential):
    """Resolve venue from trusted device storage; never accept venue from caller."""
    device = _required(device_id, "device_id")
    supplied = _required(credential, "credential")
    row = db.execute("""SELECT venue_id,credential_digest,enabled,generation
        FROM kiosk_devices WHERE device_id=?""", (device,)).fetchone()
    if row is None:
        raise PermissionError("invalid kiosk credentials")
    venue, expected, enabled, generation = row
    actual = hashlib.sha256(supplied.encode("utf-8")).hexdigest()
    if not enabled or not hmac.compare_digest(actual, expected):
        raise PermissionError("invalid kiosk credentials")
    return AuthenticatedKiosk(device, venue, generation)


def rotate_kiosk_credential(db, *, manager_id, venue_id, device_id,
                            can_manage_kiosk, now):
    actor, venue = _authorize(manager_id, venue_id, can_manage_kiosk)
    device = _required(device_id, "device_id")
    stamp = _utc(now)
    credential = secrets.token_urlsafe(32)
    digest = hashlib.sha256(credential.encode("utf-8")).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT generation,enabled FROM kiosk_devices
            WHERE venue_id=? AND device_id=?""", (venue, device)).fetchone()
        if row is None or not row[1]:
            raise ValueError("active venue kiosk not found")
        generation = row[0] + 1
        db.execute("""UPDATE kiosk_devices SET credential_digest=?,generation=?,updated_at=?
            WHERE venue_id=? AND device_id=?""",
            (digest, generation, stamp, venue, device))
        _audit(db, venue, device, actor, "rotated", generation, stamp)
    return KioskCredential(device, venue, credential, generation)


def revoke_kiosk(db, *, manager_id, venue_id, device_id,
                 can_manage_kiosk, now):
    actor, venue = _authorize(manager_id, venue_id, can_manage_kiosk)
    device = _required(device_id, "device_id")
    stamp = _utc(now)
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT generation,enabled FROM kiosk_devices
            WHERE venue_id=? AND device_id=?""", (venue, device)).fetchone()
        if row is None or not row[1]:
            raise ValueError("active venue kiosk not found")
        generation = row[0] + 1
        db.execute("""UPDATE kiosk_devices SET enabled=0,generation=?,updated_at=?
            WHERE venue_id=? AND device_id=?""",
            (generation, stamp, venue, device))
        _audit(db, venue, device, actor, "revoked", generation, stamp)
    return generation
