"""Append-only, privacy-minimal audit events for successful employee self-reads.

Call only after the existing self-service access policy and projection succeed.
This module is a domain/storage primitive; it does not expose an HTTP endpoint.
"""
from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
from pathlib import Path
from uuid import uuid4


class SelfServiceAuditConflict(RuntimeError):
    """An idempotency key was reused for a different audit event."""


class EmployeeSelfServiceReadAudit:
    def __init__(self, database: str | Path):
        self.database = str(database)

    def connect(self):
        conn = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def record_success(self, *, principal, subject_staff_id: str,
                       request_id: str, policy_version: str,
                       occurred_at: datetime | None = None) -> dict:
        if not getattr(principal, "authenticated", False):
            raise PermissionError("authentication required")
        if not getattr(principal, "membership_active", False):
            raise PermissionError("active membership required")
        venue_id = getattr(principal, "venue_id", None)
        actor_id = getattr(principal, "staff_id", None)
        for value, field in ((venue_id, "venue_id"), (actor_id, "actor_staff_id"),
                             (subject_staff_id, "subject_staff_id"),
                             (request_id, "request_id"), (policy_version, "policy_version")):
            if not isinstance(value, str) or not value.strip():
                raise PermissionError(f"trusted {field} required")
        if subject_staff_id != actor_id:
            raise PermissionError("self-service audit is limited to the authenticated employee")
        if occurred_at is None:
            occurred_at = datetime.now(timezone.utc)
        if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must be timezone-aware")
        timestamp = occurred_at.astimezone(timezone.utc).isoformat(timespec="seconds")
        event = {
            "event_id": "ssra_" + uuid4().hex,
            "venue_id": venue_id.strip(),
            "actor_staff_id": actor_id.strip(),
            "subject_staff_id": subject_staff_id.strip(),
            "record_scope": "own_records",
            "outcome": "allowed",
            "occurred_at_utc": timestamp,
            "request_id": request_id.strip(),
            "policy_version": policy_version.strip(),
        }
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            prior = conn.execute(
                """SELECT event_id,venue_id,actor_staff_id,subject_staff_id,record_scope,
                          outcome,occurred_at_utc,request_id,policy_version
                   FROM employee_self_service_read_audit
                   WHERE venue_id=? AND actor_staff_id=? AND request_id=?""",
                (event["venue_id"], event["actor_staff_id"], event["request_id"]),
            ).fetchone()
            if prior is not None:
                existing = dict(prior)
                comparable = dict(event, event_id=existing["event_id"])
                if any(existing[key] != comparable[key] for key in existing):
                    raise SelfServiceAuditConflict("request id conflicts with prior audit event")
                conn.rollback()
                return existing
            conn.execute(
                """INSERT INTO employee_self_service_read_audit
                   (event_id,venue_id,actor_staff_id,subject_staff_id,record_scope,outcome,
                    occurred_at_utc,request_id,policy_version)
                   VALUES (:event_id,:venue_id,:actor_staff_id,:subject_staff_id,:record_scope,
                           :outcome,:occurred_at_utc,:request_id,:policy_version)""",
                event,
            )
            conn.commit()
        return event
