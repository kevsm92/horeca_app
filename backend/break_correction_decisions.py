"""Transactional manager decisions for employee break-correction proposals.

An approval records a reviewed proposal only; it never rewrites source kiosk
attendance events or applies a payroll/time-record adjustment.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import sqlite3

try:
    from .break_correction_requests import BreakCorrectionRequest, decide_request
except ImportError:
    from break_correction_requests import BreakCorrectionRequest, decide_request


def init_decision_schema(db: sqlite3.Connection) -> None:
    """Install the append-only decision ledger alongside break-correction tables."""
    db.execute("""CREATE TABLE IF NOT EXISTS break_correction_decisions (
        venue_id TEXT NOT NULL,
        request_id TEXT NOT NULL,
        revision INTEGER NOT NULL CHECK(revision >= 2),
        actor_id TEXT NOT NULL,
        action TEXT NOT NULL CHECK(action IN ('APPROVED','REJECTED')),
        decided_at TEXT NOT NULL,
        note TEXT NOT NULL,
        event_id TEXT NOT NULL,
        payload TEXT NOT NULL,
        PRIMARY KEY (venue_id, request_id, revision),
        UNIQUE (event_id),
        FOREIGN KEY (venue_id, request_id)
            REFERENCES break_correction_requests(venue_id, request_id) ON DELETE RESTRICT
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS break_correction_decisions_no_update
        BEFORE UPDATE ON break_correction_decisions BEGIN
        SELECT RAISE(ABORT, 'break correction decisions are append-only');
    END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS break_correction_decisions_no_delete
        BEFORE DELETE ON break_correction_decisions BEGIN
        SELECT RAISE(ABORT, 'break correction decisions are retained');
    END""")


def decide_break_correction(db: sqlite3.Connection, *, principal,
                            request_id: str, expected_revision: int,
                            approve: bool, note: str,
                            decided_at: datetime, manager_can_review) -> BreakCorrectionRequest:
    """Persist one manager decision with venue scope, explicit capability and audit.

    The authenticated principal supplies actor and venue. The caller must provide
    a trusted authorization callback that confirms the actor has the specific
    break-correction review capability in that venue. A generic manager/owner
    role is not sufficient. The proposal's source attendance event remains
    unchanged; applying an accepted correction is a separate workflow.
    """
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authentication required")
    venue = getattr(principal, "venue_id", None)
    actor = getattr(principal, "actor_id", None)
    if any(not isinstance(value, str) or not value.strip() for value in (venue, actor)):
        raise PermissionError("trusted venue and manager identity required")
    if not callable(manager_can_review) or not manager_can_review(venue, actor):
        raise PermissionError("explicit venue-scoped break-correction review permission required")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request id required")
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    if not isinstance(decided_at, datetime) or decided_at.tzinfo is None or decided_at.utcoffset() is None:
        raise ValueError("decision timestamp must be timezone-aware")

    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT request_id,venue_id,employee_id,shift_id,event_id,
            requested_occurred_at,reason,submitted_at,status,decided_at,decided_by,
            decision_note,withdrawn_at,revision
            FROM break_correction_requests WHERE venue_id=? AND request_id=?""",
            (venue, request_id)).fetchone()
        if row is None:
            raise LookupError("break correction request not found")
        if actor == row[2]:
            raise PermissionError("requesting employee cannot approve their own correction")
        if row[8] != "PENDING":
            raise ValueError("request already decided or withdrawn")
        if row[13] != expected_revision:
            raise ValueError("stale break correction revision")

        parse = lambda value: datetime.fromisoformat(value) if value is not None else None
        request = BreakCorrectionRequest(
            request_id=row[0], venue_id=row[1], employee_id=row[2], shift_id=row[3],
            event_id=row[4], requested_occurred_at=parse(row[5]), reason=row[6],
            submitted_at=parse(row[7]), status=row[8], decided_at=parse(row[9]),
            decided_by=row[10], decision_note=row[11], withdrawn_at=parse(row[12]),
        )
        decided = decide_request(request, approver_id=actor, decided_at=decided_at,
                                 approve=approve, note=note)
        revision = expected_revision + 1
        action = decided.status
        event_id = json.dumps([venue, request_id, revision, action],
                              ensure_ascii=False, separators=(",", ":"))
        payload = {
            "venue_id": venue, "request_id": request_id,
            "employee_id": request.employee_id, "shift_id": request.shift_id,
            "source_event_id": request.event_id, "actor_id": actor,
            "action": action, "decided_at": decided_at.astimezone(timezone.utc).isoformat(),
            "note": decided.decision_note, "revision": revision,
            "source_attendance_mutated": False,
        }
        cursor = db.execute("""UPDATE break_correction_requests
            SET status=?,decided_at=?,decided_by=?,decision_note=?,revision=?
            WHERE venue_id=? AND request_id=? AND status='PENDING' AND revision=?""",
            (action, payload["decided_at"], actor, decided.decision_note,
             revision, venue, request_id, expected_revision))
        if cursor.rowcount != 1:
            raise ValueError("stale break correction revision")
        db.execute("""INSERT INTO break_correction_decisions
            (venue_id,request_id,revision,actor_id,action,decided_at,note,event_id,payload)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (venue, request_id, revision, actor, action, payload["decided_at"],
             decided.decision_note, event_id, json.dumps(payload, sort_keys=True)))
        return decided
