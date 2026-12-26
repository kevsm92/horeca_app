"""Atomic SQLite persistence for employee availability requests.

Call only behind authenticated service authorization. Venue/staff identity must
come from the trusted principal, never from an HTTP payload.
"""
import sqlite3


def submit_request(db: sqlite3.Connection, *, request: dict, event: dict) -> bool:
    """Persist request plus immutable audit event atomically; return False on replay."""
    if request.get("venue_id") != event.get("venue_id") or request.get("request_id") != event.get("request_id"):
        raise ValueError("request/event scope mismatch")
    if request.get("staff_id") != event.get("staff_id") or event.get("action") != "submitted":
        raise ValueError("request/event actor or action mismatch")
    if request.get("revision") != 1 or request.get("status") != "pending":
        raise ValueError("new request must start pending at revision 1")
    db.execute("BEGIN IMMEDIATE")
    try:
        prior = db.execute(
            "SELECT request_id,venue_id,actor_id,action,from_status,to_status,request_revision,occurred_at_utc FROM staff_availability_audit WHERE event_id=?",
            (event["event_id"],),
        ).fetchone()
        expected = (event["request_id"], event["venue_id"], event["actor_id"], "submitted", None, "pending", 1, event["occurred_at"])
        if prior is not None:
            db.rollback()
            if prior != expected:
                raise ValueError("event id already used for a different audit event")
            return False
        db.execute(
            """INSERT INTO staff_availability_request
            (request_id,venue_id,staff_member_id,kind,effective_from,effective_until,
             timezone,status,revision,created_at_utc,updated_at_utc,starts_at_utc,ends_at_utc)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (request["request_id"], request["venue_id"], request["staff_id"],
             "unavailable" if request["kind"] == "unavailable" else "available",
             request["starts_at"][:10], request["ends_at"][:10], request.get("timezone", "UTC"),
             "pending", 1, event["occurred_at"], event["occurred_at"],
             request["starts_at"], request["ends_at"]),
        )
        db.execute(
            """INSERT INTO staff_availability_audit
            (event_id,request_id,venue_id,actor_id,action,from_status,to_status,request_revision,occurred_at_utc)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (event["event_id"], event["request_id"], event["venue_id"], event["actor_id"],
             "submitted", None, "pending", 1, event["occurred_at"]),
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def transition_request(db: sqlite3.Connection, *, event: dict, expected_revision: int) -> bool:
    """Atomically review/withdraw a pending request and append its audit event.

    Authorization (manager capability or request-owner check) is performed by
    the caller before this persistence boundary. Returns False for an exact
    event replay; stale revisions and event-ID collisions fail closed.
    """
    action = event.get("action")
    if action not in ("accepted", "declined", "withdrawn"):
        raise ValueError("unsupported availability transition")
    # Persistence-level defence in depth: a manager terminal decision must
    # never be authored by the employee who owns the request. Withdrawal is
    # intentionally separate because the employee is expected to withdraw it.
    if action in ("accepted", "declined") and event.get("actor_id") == event.get("staff_id"):
        raise PermissionError("request owner cannot review their own availability")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    required = ("event_id", "request_id", "venue_id", "staff_id", "actor_id", "occurred_at")
    if any(not isinstance(event.get(key), str) or not event[key].strip() for key in required):
        raise ValueError("complete event provenance required")
    db.execute("BEGIN IMMEDIATE")
    try:
        prior = db.execute(
            "SELECT request_id,venue_id,actor_id,action,from_status,to_status,request_revision,occurred_at_utc FROM staff_availability_audit WHERE event_id=?",
            (event["event_id"],),
        ).fetchone()
        target_revision = expected_revision + 1
        expected_event = (event["request_id"], event["venue_id"], event["actor_id"],
                          action, "pending", action, target_revision, event["occurred_at"])
        if prior is not None:
            db.rollback()
            if prior != expected_event:
                raise ValueError("event id already used for a different audit event")
            return False

        row = db.execute(
            """SELECT staff_member_id,status,revision FROM staff_availability_request
               WHERE request_id=? AND venue_id=?""",
            (event["request_id"], event["venue_id"]),
        ).fetchone()
        if row is None or row[0] != event["staff_id"]:
            raise PermissionError("availability request scope mismatch")
        if row[1] != "pending" or row[2] != expected_revision:
            raise RuntimeError("availability revision conflict")
        changed = db.execute(
            """UPDATE staff_availability_request
               SET status=?,revision=?,updated_at_utc=?
               WHERE request_id=? AND venue_id=? AND staff_member_id=?
                 AND status='pending' AND revision=?""",
            (action, target_revision, event["occurred_at"], event["request_id"],
             event["venue_id"], event["staff_id"], expected_revision),
        ).rowcount
        if changed != 1:
            raise RuntimeError("availability revision conflict")
        db.execute(
            """INSERT INTO staff_availability_audit
               (event_id,request_id,venue_id,actor_id,action,from_status,to_status,request_revision,occurred_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (event["event_id"], event["request_id"], event["venue_id"], event["actor_id"],
             action, "pending", action, target_revision, event["occurred_at"]),
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
