"""Atomic SQLite persistence for employee recurring weekly preferences.

Caller must authenticate/authorize and pass domain-validated template/event
objects. Identity and venue are taken from the trusted domain principal before
calling this storage boundary. Preferences are advisory, never attendance.
"""
import sqlite3


def _audit_tuple(event):
    return (
        event["venue_id"], event["preference_id"], event["employee_id"],
        event["actor_id"], event["action"], event.get("previous_revision"),
        event["revision"], event["recorded_at_utc"],
    )


def create_preference(db: sqlite3.Connection, *, template: dict, event: dict) -> bool:
    """Insert a preference and its creation event atomically; False means exact replay."""
    if (template.get("venue_id") != event.get("venue_id")
            or template.get("preference_id") != event.get("preference_id")
            or template.get("employee_id") != event.get("employee_id")
            or event.get("action") != "created" or template.get("revision") != 1):
        raise ValueError("preference and creation event scope mismatch")
    db.execute("BEGIN IMMEDIATE")
    try:
        prior = db.execute(
            """SELECT venue_id,preference_id,employee_id,actor_id,action,
                      previous_revision,revision,recorded_at_utc
               FROM staff_weekly_availability_audit WHERE event_id=?""",
            (event["event_id"],),
        ).fetchone()
        expected = _audit_tuple(event)
        if prior is not None:
            db.rollback()
            if prior != expected:
                raise ValueError("event id already used for a different audit event")
            return False
        db.execute(
            """INSERT INTO staff_weekly_availability_preference
               (venue_id,preference_id,employee_id,weekday,local_start,local_end,
                timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (template["venue_id"], template["preference_id"], template["employee_id"],
             template["weekday"], template["local_start"], template["local_end"],
             template["timezone"], template["starts_on"], template["ends_on"],
             template["label"], template["status"], template["revision"],
             event["recorded_at_utc"], event["recorded_at_utc"]),
        )
        db.execute(
            """INSERT INTO staff_weekly_availability_audit
               (event_id,venue_id,preference_id,employee_id,actor_id,action,
                previous_revision,revision,recorded_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (event["event_id"], *_audit_tuple(event)),
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def revise_preference(db: sqlite3.Connection, *, template: dict, event: dict,
                      expected_revision: int) -> bool:
    """Persist a revision or revocation with compare-and-swap and audit in one transaction."""
    if (template.get("venue_id") != event.get("venue_id")
            or template.get("preference_id") != event.get("preference_id")
            or template.get("employee_id") != event.get("employee_id")
            or event.get("action") not in {"revised", "revoked"}
            or event.get("previous_revision") != expected_revision
            or template.get("revision") != expected_revision + 1):
        raise ValueError("preference revision event mismatch")
    db.execute("BEGIN IMMEDIATE")
    try:
        prior = db.execute(
            """SELECT venue_id,preference_id,employee_id,actor_id,action,
                      previous_revision,revision,recorded_at_utc
               FROM staff_weekly_availability_audit WHERE event_id=?""",
            (event["event_id"],),
        ).fetchone()
        expected = _audit_tuple(event)
        if prior is not None:
            db.rollback()
            if prior != expected:
                raise ValueError("event id already used for a different audit event")
            return False
        changed = db.execute(
            """UPDATE staff_weekly_availability_preference
               SET local_start=?,local_end=?,starts_on=?,ends_on=?,label=?,
                   status=?,revision=?,updated_at_utc=?
               WHERE venue_id=? AND preference_id=? AND employee_id=?
                 AND status='active' AND revision=?""",
            (template["local_start"], template["local_end"], template["starts_on"],
             template["ends_on"], template["label"], template["status"],
             template["revision"], event["recorded_at_utc"], template["venue_id"],
             template["preference_id"], template["employee_id"], expected_revision),
        ).rowcount
        if changed != 1:
            raise RuntimeError("preference revision conflict or scope mismatch")
        db.execute(
            """INSERT INTO staff_weekly_availability_audit
               (event_id,venue_id,preference_id,employee_id,actor_id,action,
                previous_revision,revision,recorded_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (event["event_id"], *_audit_tuple(event)),
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def list_preferences(db: sqlite3.Connection, *, venue_id: str, employee_id: str):
    """Read only one employee's preferences within the caller-authorized venue."""
    return db.execute(
        """SELECT preference_id,weekday,local_start,local_end,timezone_name,
                  starts_on,ends_on,label,status,revision
           FROM staff_weekly_availability_preference
           WHERE venue_id=? AND employee_id=?
           ORDER BY weekday,local_start,preference_id""",
        (venue_id, employee_id),
    ).fetchall()
