"""Employee withdrawal of a pending recurring-availability correction."""
import sqlite3

def withdraw_availability_correction(*, db: sqlite3.Connection, principal, request_id: str, event_id: str, withdrawn_at_utc: str) -> bool:
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id, employee_id = getattr(principal, "venue_id", None), getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(employee_id, str) or not employee_id.strip():
        raise PermissionError("trusted employee identity required")
    for value, name in ((request_id, "request_id"), (event_id, "event_id")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + " required")
    if not isinstance(withdrawn_at_utc, str) or not withdrawn_at_utc.endswith("Z"):
        raise ValueError("withdrawn_at_utc must be a UTC timestamp ending in Z")
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("""SELECT employee_id,status FROM staff_weekly_availability_correction_request WHERE venue_id=? AND request_id=?""", (venue_id, request_id)).fetchone()
        if row is None or row[0] != employee_id:
            raise PermissionError("correction request not found in employee scope")
        if row[1] != "pending":
            raise RuntimeError("only a pending correction request can be withdrawn")
        prior = db.execute("""SELECT venue_id,request_id,employee_id,withdrawn_at_utc FROM staff_weekly_availability_correction_withdrawal WHERE event_id=?""", (event_id,)).fetchone()
        expected = (venue_id, request_id, employee_id, withdrawn_at_utc)
        if prior is not None:
            db.rollback()
            if prior != expected:
                raise ValueError("event id already used for a different withdrawal")
            return False
        existing = db.execute("""SELECT event_id,withdrawn_at_utc FROM staff_weekly_availability_correction_withdrawal WHERE venue_id=? AND request_id=?""", (venue_id, request_id)).fetchone()
        if existing is not None:
            db.rollback()
            if existing == (event_id, withdrawn_at_utc):
                return False
            raise RuntimeError("correction request already withdrawn")
        db.execute("""INSERT INTO staff_weekly_availability_correction_withdrawal(event_id,venue_id,request_id,employee_id,withdrawn_at_utc) VALUES(?,?,?,?,?)""", (event_id,venue_id,request_id,employee_id,withdrawn_at_utc))
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise

def correction_withdrawal_status(*, db, principal, request_id):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id, employee_id = getattr(principal, "venue_id", None), getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip() or not isinstance(employee_id, str) or not employee_id.strip():
        raise PermissionError("trusted employee and venue identity required")
    owner = db.execute("""SELECT employee_id FROM staff_weekly_availability_correction_request WHERE venue_id=? AND request_id=?""", (venue_id,request_id)).fetchone()
    if owner is None or owner[0] != employee_id:
        raise PermissionError("correction request not found in employee scope")
    row = db.execute("""SELECT withdrawn_at_utc FROM staff_weekly_availability_correction_withdrawal WHERE venue_id=? AND request_id=? AND employee_id=?""", (venue_id,request_id,employee_id)).fetchone()
    return {"withdrawn": row is not None, "withdrawn_at_utc": row[0] if row else None, "status_scope": "own_correction_withdrawal_only"}
