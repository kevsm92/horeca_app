"""Venue-scoped staff onboarding/offboarding lifecycle; no credentials or payroll."""
from datetime import datetime, timezone

STATUSES = {"pending", "active", "suspended", "offboarded"}
TRANSITIONS = {
    "pending": {"active", "offboarded"},
    "active": {"suspended", "offboarded"},
    "suspended": {"active", "offboarded"},
    "offboarded": set(),
}

def _venue(principal):
    if (not getattr(principal, "authenticated", False)
        or getattr(principal, "role", None) not in {"manager", "owner"}
        or not getattr(principal, "staff_id", None)
        or not getattr(principal, "venue_id", None)):
        raise PermissionError("authenticated venue manager required")
    return principal.venue_id

def _timestamp(value):
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError("occurred_at must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()

def init_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS venue_staff_lifecycle (
        venue_id TEXT NOT NULL, staff_id TEXT NOT NULL,
        display_name TEXT NOT NULL CHECK(length(trim(display_name)) > 0),
        status TEXT NOT NULL CHECK(status IN ('pending','active','suspended','offboarded')),
        revision INTEGER NOT NULL CHECK(revision >= 1),
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        PRIMARY KEY (venue_id, staff_id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS venue_staff_lifecycle_events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT, venue_id TEXT NOT NULL,
        staff_id TEXT NOT NULL, actor_staff_id TEXT NOT NULL,
        from_status TEXT, to_status TEXT NOT NULL,
        occurred_at TEXT NOT NULL, revision INTEGER NOT NULL,
        FOREIGN KEY (venue_id, staff_id)
          REFERENCES venue_staff_lifecycle(venue_id, staff_id))""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS lifecycle_events_no_update
        BEFORE UPDATE ON venue_staff_lifecycle_events
        BEGIN SELECT RAISE(ABORT, 'lifecycle events are append-only'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS lifecycle_events_no_delete
        BEFORE DELETE ON venue_staff_lifecycle_events
        BEGIN SELECT RAISE(ABORT, 'lifecycle events are append-only'); END""")

def onboard_staff(db, *, principal, staff_id, display_name, occurred_at):
    venue = _venue(principal)
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise ValueError("staff_id required")
    if not isinstance(display_name, str) or not display_name.strip():
        raise ValueError("display_name required")
    stamp = _timestamp(occurred_at)
    with db:
        db.execute("""INSERT INTO venue_staff_lifecycle
            VALUES (?, ?, ?, 'pending', 1, ?, ?)""",
            (venue, staff_id.strip(), display_name.strip(), stamp, stamp))
        db.execute("""INSERT INTO venue_staff_lifecycle_events
            (venue_id,staff_id,actor_staff_id,from_status,to_status,occurred_at,revision)
            VALUES (?,?,?,NULL,'pending',?,1)""",
            (venue, staff_id.strip(), principal.staff_id, stamp))
    return 1

def transition_staff(db, *, principal, staff_id, target_status,
                     expected_revision, occurred_at):
    venue = _venue(principal)
    if target_status not in STATUSES:
        raise ValueError("unknown staff status")
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("positive expected_revision required")
    stamp = _timestamp(occurred_at)
    with db:
        row = db.execute("""SELECT status,revision FROM venue_staff_lifecycle
            WHERE venue_id=? AND staff_id=?""", (venue, staff_id)).fetchone()
        if row is None:
            raise LookupError("staff record not found in manager venue")
        current, revision = row
        if revision != expected_revision:
            raise ValueError("staff lifecycle revision conflict")
        if target_status not in TRANSITIONS[current]:
            raise ValueError("invalid staff lifecycle transition")
        new_revision = revision + 1
        result = db.execute("""UPDATE venue_staff_lifecycle
            SET status=?,revision=?,updated_at=?
            WHERE venue_id=? AND staff_id=? AND revision=?""",
            (target_status,new_revision,stamp,venue,staff_id,expected_revision))
        if result.rowcount != 1:
            raise ValueError("staff lifecycle revision conflict")
        db.execute("""INSERT INTO venue_staff_lifecycle_events
            (venue_id,staff_id,actor_staff_id,from_status,to_status,occurred_at,revision)
            VALUES (?,?,?,?,?,?,?)""",
            (venue,staff_id,principal.staff_id,current,target_status,stamp,new_revision))
    return new_revision

def read_staff_lifecycle(db, *, principal, staff_id):
    venue = _venue(principal)
    row = db.execute("""SELECT staff_id,display_name,status,revision,created_at,updated_at
        FROM venue_staff_lifecycle WHERE venue_id=? AND staff_id=?""",
        (venue,staff_id)).fetchone()
    if row is None:
        raise LookupError("staff record not found in manager venue")
    events = db.execute("""SELECT actor_staff_id,from_status,to_status,occurred_at,revision
        FROM venue_staff_lifecycle_events WHERE venue_id=? AND staff_id=?
        ORDER BY event_id""", (venue,staff_id)).fetchall()
    return {"staff_id":row[0],"display_name":row[1],"status":row[2],
        "revision":row[3],"created_at":row[4],"updated_at":row[5],
        "events":[{"actor_staff_id":e[0],"from_status":e[1],"to_status":e[2],
            "occurred_at":e[3],"revision":e[4]} for e in events]}
