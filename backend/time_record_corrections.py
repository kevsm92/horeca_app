"""Append-only, manager-reviewed corrections for kiosk attendance events.

This is a SQLite domain slice, not an HTTP endpoint. Callers must supply
server-resolved employee/manager identities and venue-scoped authorization.
"""
from datetime import datetime, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class CorrectionConflict(ValueError):
    """Stale revision or a request that is no longer reviewable."""


def _instant(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be a timezone-aware datetime")
    return value.astimezone(timezone.utc).isoformat()


def _zone(name):
    if not isinstance(name, str) or not name:
        raise ValueError("IANA timezone required")
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("unknown IANA timezone") from None
    return name


def init_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS time_correction_requests (
        request_id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, staff_id TEXT NOT NULL,
        event_id TEXT NOT NULL, proposed_at TEXT NOT NULL, timezone TEXT NOT NULL,
        explanation TEXT NOT NULL, status TEXT NOT NULL
          CHECK(status IN ('submitted','approved','rejected')),
        version INTEGER NOT NULL CHECK(version > 0),
        submitted_at TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS time_correction_decisions (
        decision_id TEXT PRIMARY KEY, request_id TEXT NOT NULL,
        venue_id TEXT NOT NULL, manager_id TEXT NOT NULL,
        decision TEXT NOT NULL CHECK(decision IN ('approved','rejected')),
        reason TEXT NOT NULL, decided_at TEXT NOT NULL, request_version INTEGER NOT NULL,
        FOREIGN KEY(request_id) REFERENCES time_correction_requests(request_id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS time_event_adjustments (
        adjustment_id TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE,
        decision_id TEXT NOT NULL UNIQUE, venue_id TEXT NOT NULL,
        staff_id TEXT NOT NULL, original_event_id TEXT NOT NULL,
        corrected_at TEXT NOT NULL, timezone TEXT NOT NULL, created_at TEXT NOT NULL,
        FOREIGN KEY(request_id) REFERENCES time_correction_requests(request_id),
        FOREIGN KEY(decision_id) REFERENCES time_correction_decisions(decision_id))""")
    for table in ("time_correction_decisions", "time_event_adjustments"):
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_update
            BEFORE UPDATE ON {table}
            BEGIN SELECT RAISE(ABORT, 'correction audit records are immutable'); END""")
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_delete
            BEFORE DELETE ON {table}
            BEGIN SELECT RAISE(ABORT, 'correction audit records are immutable'); END""")


def submit_correction(db, *, venue_id, staff_id, event_id, proposed_at, timezone_name,
                      explanation, server_now, employee_can_access):
    """Employee submits a correction only for their own event in their venue."""
    if not all(isinstance(v, str) and v.strip() for v in (venue_id, staff_id, event_id)):
        raise ValueError("venue, staff and event identifiers are required")
    if not callable(employee_can_access) or not employee_can_access(venue_id, staff_id):
        raise PermissionError("active employee membership required")
    if not isinstance(explanation, str) or not explanation.strip() or len(explanation) > 2000:
        raise ValueError("a concise explanation (1-2000 characters) is required")
    proposed = _instant(proposed_at, "proposed_at")
    submitted = _instant(server_now, "server_now")
    zone = _zone(timezone_name)
    with db:
        db.execute("BEGIN IMMEDIATE")
        event = db.execute("""SELECT venue_id,staff_id FROM kiosk_attendance_events
            WHERE event_id=?""", (event_id,)).fetchone()
        if event is None or event != (venue_id, staff_id):
            raise LookupError("time event not found")
        request_id = str(uuid4())
        db.execute("""INSERT INTO time_correction_requests
            (request_id,venue_id,staff_id,event_id,proposed_at,timezone,explanation,
             status,version,submitted_at) VALUES (?,?,?,?,?,?,?,'submitted',1,?)""",
            (request_id,venue_id,staff_id,event_id,proposed,zone,explanation.strip(),submitted))
        return request_id


def decide_correction(db, *, request_id, manager_venue_id, manager_id, decision,
                      reason, expected_version, server_now, manager_can_review):
    """Approve or reject with venue grant, no self-approval and CAS revision."""
    if decision not in {"approved", "rejected"}:
        raise ValueError("decision must be approved or rejected")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
        raise ValueError("a reason (1-2000 characters) is required")
    if not isinstance(expected_version, int) or expected_version < 1:
        raise ValueError("expected_version must be a positive integer")
    decided = _instant(server_now, "server_now")
    if not callable(manager_can_review) or not manager_can_review(manager_venue_id, manager_id):
        raise PermissionError("venue-scoped time-record review grant required")
    with db:
        db.execute("BEGIN IMMEDIATE")
        request = db.execute("""SELECT venue_id,staff_id,event_id,proposed_at,timezone,status,version
            FROM time_correction_requests WHERE request_id=?""", (request_id,)).fetchone()
        if request is None or request[0] != manager_venue_id:
            raise LookupError("correction request not found")
        venue_id, staff_id, event_id, proposed, zone, status, version = request
        if manager_id == staff_id:
            raise PermissionError("requesting employee cannot approve their own correction")
        if status != "submitted" or version != expected_version:
            raise CorrectionConflict("request is no longer submitted at expected version")
        event = db.execute("""SELECT venue_id,staff_id FROM kiosk_attendance_events
            WHERE event_id=?""", (event_id,)).fetchone()
        if event != (venue_id, staff_id):
            raise LookupError("original time event not found")
        decision_id = str(uuid4())
        next_version = version + 1
        db.execute("""INSERT INTO time_correction_decisions
            (decision_id,request_id,venue_id,manager_id,decision,reason,decided_at,request_version)
            VALUES (?,?,?,?,?,?,?,?)""",
            (decision_id,request_id,venue_id,manager_id,decision,reason.strip(),decided,next_version))
        changed = db.execute("""UPDATE time_correction_requests
            SET status=?,version=? WHERE request_id=? AND status='submitted' AND version=?""",
            (decision,next_version,request_id,expected_version)).rowcount
        if changed != 1:
            raise CorrectionConflict("request revision changed")
        if decision == "approved":
            db.execute("""INSERT INTO time_event_adjustments
                (adjustment_id,request_id,decision_id,venue_id,staff_id,original_event_id,
                 corrected_at,timezone,created_at) VALUES (?,?,?,?,?,?,?,?,?)""",
                (str(uuid4()),request_id,decision_id,venue_id,staff_id,event_id,
                 proposed,zone,decided))
        return {"decision_id": decision_id, "status": decision, "version": next_version}
