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
        if db.execute("SELECT 1 FROM staff_availability_audit WHERE event_id=?", (event["event_id"],)).fetchone():
            db.rollback()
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
