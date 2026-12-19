"""Authorization and command envelope for revoking a pending staff invitation.

Pure policy: the caller must atomically compare-and-set the invitation revision,
append the audit event, and revoke the digest. This module never sends messages.
"""
from datetime import datetime, timezone


def authorize_invitation_revocation(*, invitation, principal, expected_revision,
                                    event_id, occurred_at):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = invitation.get("venue_id")
    invitation_id = invitation.get("invitation_id")
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("invitation venue required")
    if not isinstance(invitation_id, str) or not invitation_id:
        raise ValueError("invitation id required")
    if getattr(principal, "venue_id", None) != venue_id:
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("staff invitation manager role required")
    if "staff.invitation.revoke" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("staff invitation revoke capability required")
    if invitation.get("status") != "pending":
        raise ValueError("only pending invitations can be revoked")

    revision = invitation.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("invalid invitation revision")
    if isinstance(expected_revision, bool) or expected_revision != revision:
        raise RuntimeError("invitation revision conflict")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("audit event id required")
    if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("server timestamp must be timezone-aware")
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id:
        raise PermissionError("authenticated actor identity required")

    return {
        "invitation_id": invitation_id,
        "venue_id": venue_id,
        "expected_status": "pending",
        "expected_revision": revision,
        "new_status": "revoked",
        "new_revision": revision + 1,
        "revoked_by_actor_id": actor_id,
        "revoked_at_utc": occurred_at.astimezone(timezone.utc).isoformat(),
        "audit_event": {
            "event_id": event_id,
            "invitation_id": invitation_id,
            "venue_id": venue_id,
            "actor_id": actor_id,
            "action": "revoked",
            "occurred_at_utc": occurred_at.astimezone(timezone.utc).isoformat(),
        },
        "raw_token_must_not_be_returned_or_logged": True,
        "delivery_required": False,
    }
