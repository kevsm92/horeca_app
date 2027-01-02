"""Atomic SQLite staff offboarding persistence boundary.

The caller must authenticate and authorize before calling this function. The
function rechecks venue, identity and expected employment state under a write
lock, disables credentials, revokes grants and appends audit evidence atomically.
"""
from datetime import datetime, timezone


def offboard_staff(connection, *, scope, request_id, event_id, occurred_at):
    required = ("membership_id", "venue_id", "staff_identity_id",
                "offboarded_by_actor_id", "expected_status")
    if not isinstance(scope, dict) or any(
        not isinstance(scope.get(key), str) or not scope[key] for key in required
    ):
        raise ValueError("authorized offboarding scope is incomplete")
    if scope["expected_status"] not in ("pending", "active"):
        raise ValueError("unsupported expected status")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request id required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if (not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None
            or occurred_at.utcoffset() is None):
        raise ValueError("timezone-aware server timestamp required")

    timestamp = occurred_at.astimezone(timezone.utc).isoformat()
    venue_id = scope["venue_id"]
    staff_id = scope["staff_identity_id"]
    actor_id = scope["offboarded_by_actor_id"]
    if connection.in_transaction:
        raise RuntimeError("offboarding requires an independent transaction boundary")

    connection.execute("BEGIN IMMEDIATE")
    try:
        row = connection.execute(
            """SELECT employment_state FROM staff_member
               WHERE staff_member_id=? AND venue_id=?""",
            (staff_id, venue_id),
        ).fetchone()
        expected = "onboarding" if scope["expected_status"] == "pending" else "active"
        if row is None or row[0] != expected:
            raise RuntimeError("staff state conflict or inaccessible identity")

        changed = connection.execute(
            """UPDATE staff_member SET employment_state='offboarded', updated_at_utc=?
               WHERE staff_member_id=? AND venue_id=? AND employment_state=?""",
            (timestamp, staff_id, venue_id, expected),
        ).rowcount
        if changed != 1:
            raise RuntimeError("staff state conflict")

        connection.execute(
            """UPDATE staff_login SET disabled_at_utc=?,
                      credential_version=credential_version+1
               WHERE staff_member_id=? AND venue_id=? AND disabled_at_utc IS NULL""",
            (timestamp, staff_id, venue_id),
        )
        connection.execute(
            """UPDATE staff_role_grant SET revoked_at_utc=?, reason_code='offboarded'
               WHERE staff_member_id=? AND venue_id=? AND revoked_at_utc IS NULL""",
            (timestamp, staff_id, venue_id),
        )
        connection.execute(
            """INSERT INTO staff_audit_event
               (event_id, venue_id, actor_id, subject_staff_id, action,
                occurred_at_utc, request_id, metadata_json)
               VALUES (?, ?, ?, ?, 'offboarded', ?, ?, '{}')""",
            (event_id, venue_id, actor_id, staff_id, timestamp, request_id),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise

    return {
        "staff_member_id": staff_id,
        "venue_id": venue_id,
        "employment_state": "offboarded",
        "credentials_disabled": True,
        "role_grants_revoked": True,
        "historical_records_preserved": True,
        "occurred_at_utc": timestamp,
    }
