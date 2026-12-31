"""SQLite-backed append-only persistence for station-target draft rejections.

This is an offline domain adapter. The caller must supply a principal obtained
from a trusted authenticated session; this module exposes no HTTP endpoint.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone


def init_schema(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS station_target_revisions (
        venue_id TEXT NOT NULL,
        target_set_id TEXT NOT NULL,
        revision INTEGER NOT NULL CHECK (revision > 0),
        PRIMARY KEY (venue_id, target_set_id, revision)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS station_target_approvals (
        venue_id TEXT NOT NULL,
        target_set_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        PRIMARY KEY (venue_id, target_set_id, revision),
        FOREIGN KEY (venue_id, target_set_id, revision)
          REFERENCES station_target_revisions(venue_id, target_set_id, revision)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS station_target_rejections (
        venue_id TEXT NOT NULL,
        target_set_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        rejected_by TEXT NOT NULL,
        rejected_at TEXT NOT NULL,
        reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
        PRIMARY KEY (venue_id, target_set_id, revision),
        FOREIGN KEY (venue_id, target_set_id, revision)
          REFERENCES station_target_revisions(venue_id, target_set_id, revision)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS station_target_audit (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        venue_id TEXT NOT NULL,
        target_set_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        action TEXT NOT NULL CHECK (action = 'rejected'),
        actor_id TEXT NOT NULL,
        occurred_at TEXT NOT NULL,
        reason TEXT NOT NULL
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS station_target_rejections_no_update
        BEFORE UPDATE ON station_target_rejections
        BEGIN SELECT RAISE(ABORT, 'station target rejections are immutable'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS station_target_rejections_no_delete
        BEFORE DELETE ON station_target_rejections
        BEGIN SELECT RAISE(ABORT, 'station target rejections are immutable'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS station_target_audit_no_update
        BEFORE UPDATE ON station_target_audit
        BEGIN SELECT RAISE(ABORT, 'station target audit is append-only'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS station_target_audit_no_delete
        BEFORE DELETE ON station_target_audit
        BEGIN SELECT RAISE(ABORT, 'station target audit is append-only'); END""")
    db.commit()


def _manager_context(principal) -> tuple[str, str]:
    if (not getattr(principal, "authenticated", False)
            or getattr(principal, "role", None) not in ("manager", "owner")):
        raise PermissionError("authenticated venue manager required")
    venue_id = getattr(principal, "venue_id", None)
    actor_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip() or not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("trusted manager and venue context required")
    return venue_id, actor_id


def reject_revision(
    db: sqlite3.Connection, *, principal, target_set_id: str, revision: int,
    expected_revision: int, rejected_at: datetime, reason: str,
) -> dict[str, object]:
    """Atomically reject the exact latest unapproved draft revision.

    Rejections are unique and append-only. A rejection never deletes a draft or
    changes an earlier approval. SQLite's IMMEDIATE transaction serializes
    competing managers before the latest-revision check.
    """
    venue_id, actor_id = _manager_context(principal)
    if not isinstance(target_set_id, str) or not target_set_id.strip():
        raise ValueError("target_set_id is required")
    if type(revision) is not int or revision < 1 or type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("revision values must be positive integers")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("rejection reason is required")
    if (not isinstance(rejected_at, datetime) or rejected_at.tzinfo is None
            or rejected_at.utcoffset() is None):
        raise ValueError("rejected_at must be timezone-aware")
    timestamp = rejected_at.astimezone(timezone.utc).isoformat()
    clean_reason = reason.strip()

    try:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT MAX(revision) FROM station_target_revisions WHERE venue_id=? AND target_set_id=?",
            (venue_id, target_set_id),
        ).fetchone()
        latest = row[0] if row and row[0] is not None else 0
        exists = db.execute(
            "SELECT 1 FROM station_target_revisions WHERE venue_id=? AND target_set_id=? AND revision=?",
            (venue_id, target_set_id, revision),
        ).fetchone()
        if not exists:
            raise LookupError("target draft not found in authenticated venue")
        if latest != expected_revision or revision != latest:
            raise RuntimeError("stale target revision")
        if db.execute(
            "SELECT 1 FROM station_target_approvals WHERE venue_id=? AND target_set_id=? AND revision=?",
            (venue_id, target_set_id, revision),
        ).fetchone():
            raise RuntimeError("approved target revision cannot be rejected")
        db.execute(
            "INSERT INTO station_target_rejections VALUES (?,?,?,?,?,?)",
            (venue_id, target_set_id, revision, actor_id, timestamp, clean_reason),
        )
        db.execute(
            "INSERT INTO station_target_audit (venue_id,target_set_id,revision,action,actor_id,occurred_at,reason) VALUES (?,?,?,?,?,?,?)",
            (venue_id, target_set_id, revision, "rejected", actor_id, timestamp, clean_reason),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "venue_id": venue_id,
        "target_set_id": target_set_id,
        "revision": revision,
        "rejected_by": actor_id,
        "rejected_at": timestamp,
        "reason": clean_reason,
    }
