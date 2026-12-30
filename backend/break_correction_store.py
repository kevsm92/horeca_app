"""Venue-scoped SQLite persistence for employee break-correction proposals.

Source kiosk attendance events remain immutable. This adapter persists only the
employee's proposal and an append-only submission audit event; manager decisions
are intentionally handled by a separate reviewed increment.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import sqlite3

try:
    from .break_correction_requests import BreakCorrectionRequest, submit_request
except ImportError:  # direct execution from backend/ during local focused tests
    from break_correction_requests import BreakCorrectionRequest, submit_request


def init_schema(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS break_correction_requests (
        venue_id TEXT NOT NULL,
        request_id TEXT NOT NULL,
        employee_id TEXT NOT NULL,
        shift_id TEXT NOT NULL,
        event_id TEXT NOT NULL,
        requested_occurred_at TEXT NOT NULL,
        reason TEXT NOT NULL,
        submitted_at TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('PENDING','APPROVED','REJECTED','WITHDRAWN')),
        decided_at TEXT,
        decided_by TEXT,
        decision_note TEXT,
        withdrawn_at TEXT,
        revision INTEGER NOT NULL CHECK(revision >= 1),
        PRIMARY KEY (venue_id, request_id)
    )""")
    db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS break_correction_one_pending_per_event
        ON break_correction_requests(venue_id, employee_id, event_id)
        WHERE status='PENDING'""")
    db.execute("""CREATE TABLE IF NOT EXISTS break_correction_audit (
        event_id TEXT PRIMARY KEY,
        venue_id TEXT NOT NULL,
        request_id TEXT NOT NULL,
        employee_id TEXT NOT NULL,
        actor_id TEXT NOT NULL,
        action TEXT NOT NULL CHECK(action='SUBMITTED'),
        occurred_at TEXT NOT NULL,
        revision INTEGER NOT NULL CHECK(revision >= 1),
        payload TEXT NOT NULL,
        FOREIGN KEY (venue_id, request_id)
            REFERENCES break_correction_requests(venue_id, request_id) ON DELETE RESTRICT
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS break_correction_audit_no_update
        BEFORE UPDATE ON break_correction_audit BEGIN
        SELECT RAISE(ABORT, 'break correction audit is append-only');
    END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS break_correction_audit_no_delete
        BEFORE DELETE ON break_correction_audit BEGIN
        SELECT RAISE(ABORT, 'break correction audit is retained');
    END""")


def _principal(principal):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue = getattr(principal, "venue_id", None)
    employee = getattr(principal, "staff_id", None)
    actor = getattr(principal, "actor_id", None)
    if any(not isinstance(value, str) or not value.strip()
           for value in (venue, employee, actor)):
        raise PermissionError("trusted venue and employee identity required")
    return venue, employee, actor


def _utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def submit_break_correction(db: sqlite3.Connection, *, principal, source_event,
                            request_id: str, shift_id: str,
                            requested_occurred_at: datetime, reason: str,
                            submitted_at: datetime) -> BreakCorrectionRequest:
    """Persist one employee-owned proposal and its immutable submission event."""
    venue, employee, actor = _principal(principal)
    if not isinstance(source_event, dict):
        raise ValueError("trusted source attendance event required")
    if source_event.get("venue_id") != venue or source_event.get("staff_id") != employee:
        raise PermissionError("attendance event is outside employee scope")
    if source_event.get("event_type") not in {"break_start", "break_end"}:
        raise ValueError("break correction requires a break attendance event")
    if not isinstance(shift_id, str) or not shift_id.strip():
        raise ValueError("shift id required")

    request = submit_request(
        request_id=request_id, venue_id=venue, employee_id=employee,
        shift_id=shift_id, event_id=source_event.get("event_id"),
        requested_occurred_at=requested_occurred_at, reason=reason,
        submitted_at=submitted_at,
    )
    # Audit IDs encode the venue/request tuple so equal request IDs in two
    # venues cannot collide in the globally keyed append-only audit table.
    event_id = json.dumps([venue, request.request_id, "submitted"],
                          ensure_ascii=False, separators=(",", ":"))
    payload = {
        "request_id": request.request_id, "venue_id": venue,
        "employee_id": employee, "shift_id": shift_id,
        "event_id": request.event_id,
        "requested_occurred_at": _utc(request.requested_occurred_at),
        "reason": request.reason, "submitted_at": _utc(request.submitted_at),
    }
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT employee_id,shift_id,event_id,requested_occurred_at,reason,submitted_at "
            "FROM break_correction_requests WHERE venue_id=? AND request_id=?",
            (venue, request.request_id),
        ).fetchone()
        expected = (employee, shift_id, request.event_id,
                    payload["requested_occurred_at"], request.reason,
                    payload["submitted_at"])
        if existing is not None:
            if tuple(existing) != expected:
                raise ValueError("request id reused with different payload")
            return read_break_correction(db, principal=principal,
                                         request_id=request.request_id)

        db.execute("""INSERT INTO break_correction_requests
            (venue_id,request_id,employee_id,shift_id,event_id,requested_occurred_at,
             reason,submitted_at,status,revision)
            VALUES (?,?,?,?,?,?,?,?, 'PENDING',1)""",
            (venue, request.request_id, employee, shift_id, request.event_id,
             payload["requested_occurred_at"], request.reason,
             payload["submitted_at"]))
        audit = {**payload, "event_id": event_id, "actor_id": actor,
                 "action": "SUBMITTED", "occurred_at": payload["submitted_at"],
                 "revision": 1}
        db.execute("""INSERT INTO break_correction_audit
            (event_id,venue_id,request_id,employee_id,actor_id,action,occurred_at,revision,payload)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (event_id, venue, request.request_id, employee, actor, "SUBMITTED",
             payload["submitted_at"], 1, json.dumps(audit, sort_keys=True)))
    return request


def read_break_correction(db: sqlite3.Connection, *, principal,
                          request_id: str) -> BreakCorrectionRequest:
    """Return only the authenticated employee's same-venue correction proposal."""
    venue, employee, _ = _principal(principal)
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request id required")
    row = db.execute("""SELECT request_id,venue_id,employee_id,shift_id,event_id,
        requested_occurred_at,reason,submitted_at,status,decided_at,decided_by,
        decision_note,withdrawn_at FROM break_correction_requests
        WHERE venue_id=? AND request_id=? AND employee_id=?""",
        (venue, request_id, employee)).fetchone()
    if row is None:
        raise LookupError("break correction request not found")
    parse = lambda value: datetime.fromisoformat(value) if value is not None else None
    return BreakCorrectionRequest(
        request_id=row[0], venue_id=row[1], employee_id=row[2], shift_id=row[3],
        event_id=row[4], requested_occurred_at=parse(row[5]), reason=row[6],
        submitted_at=parse(row[7]), status=row[8], decided_at=parse(row[9]),
        decided_by=row[10], decision_note=row[11], withdrawn_at=parse(row[12]),
    )
