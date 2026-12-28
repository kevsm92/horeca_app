"""Atomic offline revocation of a pending staff invitation.

The caller supplies a trusted authenticated principal. Venue scope is always
resolved from that principal; no route, credential delivery, or account change
is performed here.
"""
from staff_invitation_revocation_policy import authorize_invitation_revocation


def revoke_invitation(db, *, principal, invitation_id, expected_revision,
                      event_id, request_id, occurred_at):
    """Revoke one pending invitation and append its audit event atomically."""
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request id required")
    venue_id = getattr(principal, "venue_id", None)
    if not getattr(principal, "authenticated", False) or not isinstance(venue_id, str) or not venue_id:
        raise PermissionError("authenticated trusted venue required")

    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute(
            """SELECT invitation_id, staff_member_id, venue_id, token_digest,
                      issued_by_actor_id, issued_at_utc, expires_at_utc,
                      status, consumed_at_utc, revoked_at_utc, revision
               FROM staff_invitation WHERE venue_id=? AND invitation_id=?""",
            (venue_id, invitation_id),
        ).fetchone()
        if row is None:
            raise LookupError("invitation not found")
        columns = (
            "invitation_id", "staff_member_id", "venue_id", "token_digest",
            "issued_by_actor_id", "issued_at_utc", "expires_at_utc", "status",
            "consumed_at_utc", "revoked_at_utc", "revision",
        )
        invitation = dict(zip(columns, row))
        command = authorize_invitation_revocation(
            invitation=invitation, principal=principal,
            expected_revision=expected_revision, event_id=event_id,
            occurred_at=occurred_at,
        )
        cursor = db.execute(
            """UPDATE staff_invitation
               SET status='revoked', revoked_at_utc=?, revision=?
               WHERE venue_id=? AND invitation_id=? AND status='pending' AND revision=?""",
            (command["revoked_at_utc"], command["new_revision"], venue_id,
             invitation_id, command["expected_revision"]),
        )
        if cursor.rowcount != 1:
            raise RuntimeError("invitation revision conflict")
        audit = command["audit_event"]
        db.execute(
            """INSERT INTO staff_invitation_audit
               (event_id, invitation_id, venue_id, actor_id, action,
                occurred_at_utc, request_id)
               VALUES (?, ?, ?, ?, 'revoked', ?, ?)""",
            (audit["event_id"], audit["invitation_id"], audit["venue_id"],
             audit["actor_id"], audit["occurred_at_utc"], request_id),
        )
        db.commit()
        return {
            "invitation_id": invitation_id,
            "venue_id": venue_id,
            "status": "revoked",
            "revision": command["new_revision"],
            "revoked_at_utc": command["revoked_at_utc"],
            "audit_event_id": event_id,
            "delivery_performed": False,
            "raw_token_returned": False,
        }
    except Exception:
        db.rollback()
        raise
