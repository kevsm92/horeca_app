"""SQLite persistence primitives for venue-scoped staff memberships.

This module stores only identity references and membership lifecycle metadata.
It deliberately excludes employee contact, health, payroll and credential data.
Service callers must authorize the authenticated principal before writes.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS staff_venue_memberships (
    membership_id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL CHECK (length(trim(business_id)) > 0),
    venue_id TEXT NOT NULL CHECK (length(trim(venue_id)) > 0),
    staff_identity_id TEXT NOT NULL CHECK (length(trim(staff_identity_id)) > 0),
    state TEXT NOT NULL CHECK (state IN ('pending', 'active', 'suspended', 'ended')),
    revision INTEGER NOT NULL CHECK (revision >= 1),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (business_id, venue_id, staff_identity_id)
);
CREATE INDEX IF NOT EXISTS idx_staff_membership_venue_state
    ON staff_venue_memberships (business_id, venue_id, state);
CREATE TABLE IF NOT EXISTS staff_membership_events (
    event_id TEXT PRIMARY KEY,
    membership_id TEXT NOT NULL REFERENCES staff_venue_memberships(membership_id),
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    from_state TEXT,
    to_state TEXT NOT NULL CHECK (to_state IN ('pending', 'active', 'suspended', 'ended')),
    revision INTEGER NOT NULL CHECK (revision >= 1),
    actor_id TEXT NOT NULL CHECK (length(trim(actor_id)) > 0),
    occurred_at TEXT NOT NULL,
    reason_category TEXT
);
CREATE INDEX IF NOT EXISTS idx_staff_membership_events_scope
    ON staff_membership_events (business_id, venue_id, membership_id, revision);
CREATE TRIGGER IF NOT EXISTS staff_membership_events_scope_guard
BEFORE INSERT ON staff_membership_events
WHEN NOT EXISTS (
    SELECT 1 FROM staff_venue_memberships m
    WHERE m.membership_id = NEW.membership_id
      AND m.business_id = NEW.business_id
      AND m.venue_id = NEW.venue_id
      AND m.state = NEW.to_state
      AND m.revision = NEW.revision
)
BEGIN
    SELECT RAISE(ABORT, 'membership event scope or revision mismatch');
END;
CREATE TRIGGER IF NOT EXISTS staff_membership_events_no_update
BEFORE UPDATE ON staff_membership_events
BEGIN SELECT RAISE(ABORT, 'membership events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS staff_membership_events_no_delete
BEFORE DELETE ON staff_membership_events
BEGIN SELECT RAISE(ABORT, 'membership events are append-only'); END;
"""


class MembershipConflict(RuntimeError):
    """A membership uniqueness or revision conflict."""


class MembershipStore:
    def __init__(self, database: str | Path):
        self.database = str(database)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def create(self, *, membership_id: str, business_id: str, venue_id: str,
               staff_identity_id: str, state: str, occurred_at: str,
               actor_id: str) -> dict:
        if state not in {"pending", "active"}:
            raise ValueError("new membership must start pending or active")
        values = (membership_id, business_id, venue_id, staff_identity_id,
                  state, 1, occurred_at, occurred_at)
        try:
            with self.connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("""INSERT INTO staff_venue_memberships
                    (membership_id,business_id,venue_id,staff_identity_id,state,
                     revision,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)""", values)
                conn.execute("""INSERT INTO staff_membership_events
                    (event_id,membership_id,business_id,venue_id,from_state,to_state,
                     revision,actor_id,occurred_at,reason_category)
                    VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (f"membership-created:{membership_id}", membership_id, business_id,
                     venue_id, None, state, 1, actor_id, occurred_at, "created"))
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise MembershipConflict("membership already exists or violates constraints") from exc
        return self.get(business_id=business_id, venue_id=venue_id,
                        membership_id=membership_id)

    def get(self, *, business_id: str, venue_id: str,
            membership_id: str) -> Optional[dict]:
        with self.connect() as conn:
            row = conn.execute("""SELECT membership_id,business_id,venue_id,
                staff_identity_id,state,revision,created_at,updated_at
                FROM staff_venue_memberships
                WHERE business_id=? AND venue_id=? AND membership_id=?""",
                (business_id, venue_id, membership_id)).fetchone()
        return dict(row) if row else None

    def list_events(self, *, business_id: str, venue_id: str,
                    membership_id: str) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute("""SELECT event_id,membership_id,business_id,venue_id,
                from_state,to_state,revision,actor_id,occurred_at,reason_category
                FROM staff_membership_events
                WHERE business_id=? AND venue_id=? AND membership_id=?
                ORDER BY revision,event_id""",
                (business_id, venue_id, membership_id)).fetchall()
        return [dict(row) for row in rows]
