"""Employee request / manager review workflow for availability corrections.

Approval records a decision only; it never silently mutates the preference.
A separately authorized, revision-checked preference revision is required.
"""
import re

_TIME = re.compile(r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")


def _identity(principal, field):
    value = getattr(principal, field, None)
    if not isinstance(value, str) or not value.strip():
        raise PermissionError("trusted " + field.replace("_id", "") + " identity required")
    return value


def submit_availability_correction(*, db, principal, request_id, preference_id,
                                    requested_local_start, requested_local_end,
                                    reason, recorded_at_utc):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = _identity(principal, "venue_id")
    employee_id = _identity(principal, "staff_id")
    actor_id = employee_id
    for value, name in ((request_id, "request_id"), (preference_id, "preference_id")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + " required")
    if not _TIME.fullmatch(requested_local_start or "") or not _TIME.fullmatch(requested_local_end or ""):
        raise ValueError("requested times must use valid 24-hour HH:MM")
    if requested_local_start >= requested_local_end:
        raise ValueError("requested end must be after start; overnight windows require a separate preference")
    if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 240:
        raise ValueError("reason must contain 1 to 240 characters")
    if not isinstance(recorded_at_utc, str) or not recorded_at_utc.endswith("Z"):
        raise ValueError("recorded_at_utc must be a UTC timestamp ending in Z")

    db.execute("BEGIN IMMEDIATE")
    try:
        existing = db.execute(
            """SELECT preference_id, employee_id, requested_local_start,
                      requested_local_end, reason, status
               FROM staff_weekly_availability_correction_request
               WHERE venue_id=? AND request_id=?""", (venue_id, request_id)
        ).fetchone()
        expected = (preference_id, employee_id, requested_local_start,
                    requested_local_end, reason.strip(), "pending")
        if existing is not None:
            db.rollback()
            if existing != expected:
                raise ValueError("request id already used for a different correction")
            return False
        preference = db.execute(
            """SELECT revision, status FROM staff_weekly_availability_preference
               WHERE venue_id=? AND preference_id=? AND employee_id=?""",
            (venue_id, preference_id, employee_id)
        ).fetchone()
        if preference is None or preference[1] != "active":
            raise PermissionError("active own preference not found")
        db.execute(
            """INSERT INTO staff_weekly_availability_correction_request
               (venue_id,request_id,preference_id,employee_id,requested_by,base_revision,
                requested_local_start,requested_local_end,reason,status,created_at_utc)
               VALUES (?,?,?,?,?,?,?,?,?,'pending',?)""",
            (venue_id, request_id, preference_id, employee_id, actor_id, preference[0],
             requested_local_start, requested_local_end, reason.strip(), recorded_at_utc)
        )
        db.execute(
            """INSERT INTO staff_weekly_availability_correction_event
               (event_id,venue_id,request_id,actor_id,action,recorded_at_utc)
               VALUES (?,?,?,?, 'submitted', ?)""",
            ("submit:" + request_id, venue_id, request_id, actor_id, recorded_at_utc)
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def review_availability_correction(*, db, principal, request_id, decision,
                                   event_id, reviewed_at_utc, review_note=""):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = _identity(principal, "venue_id")
    reviewer_id = _identity(principal, "staff_id")
    if getattr(principal, "can_manage_staff", False) is not True:
        raise PermissionError("staff-management permission required")
    if decision not in {"approved", "rejected"}:
        raise ValueError("decision must be approved or rejected")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request_id required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event_id required")
    if not isinstance(reviewed_at_utc, str) or not reviewed_at_utc.endswith("Z"):
        raise ValueError("reviewed_at_utc must be a UTC timestamp ending in Z")
    if not isinstance(review_note, str) or len(review_note) > 240:
        raise ValueError("review_note must be at most 240 characters")

    db.execute("BEGIN IMMEDIATE")
    try:
        request = db.execute(
            """SELECT preference_id, employee_id, base_revision, status
               FROM staff_weekly_availability_correction_request
               WHERE venue_id=? AND request_id=?""", (venue_id, request_id)
        ).fetchone()
        if request is None:
            raise PermissionError("correction request not found in authorized venue")
        if request[3] != "pending":
            raise RuntimeError("correction request already reviewed")
        current = db.execute(
            """SELECT revision, status FROM staff_weekly_availability_preference
               WHERE venue_id=? AND preference_id=? AND employee_id=?""",
            (venue_id, request[0], request[1])
        ).fetchone()
        if current is None or current[1] != "active" or current[0] != request[2]:
            raise RuntimeError("preference changed; correction request is stale")
        changed = db.execute(
            """UPDATE staff_weekly_availability_correction_request
               SET status=?, reviewed_by=?, reviewed_at_utc=?, review_note=?
               WHERE venue_id=? AND request_id=? AND status='pending'""",
            (decision, reviewer_id, reviewed_at_utc, review_note.strip(),
             venue_id, request_id)
        ).rowcount
        if changed != 1:
            raise RuntimeError("correction review conflict")
        db.execute(
            """INSERT INTO staff_weekly_availability_correction_event
               (event_id,venue_id,request_id,actor_id,action,recorded_at_utc)
               VALUES (?,?,?,?,?,?)""",
            (event_id, venue_id, request_id, reviewer_id, decision, reviewed_at_utc)
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
