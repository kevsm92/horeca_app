"""Revision-checked, append-only venue membership transitions.
This persistence primitive is not an HTTP endpoint. Callers must authorize the
actor and derive business/venue scope from trusted server-side session state.
"""
from __future__ import annotations
from datetime import datetime, timezone
from staff_membership_store import MembershipConflict

_ALLOWED = {
    "pending": frozenset({"active", "suspended", "ended"}),
    "active": frozenset({"suspended", "ended"}),
    "suspended": frozenset({"active", "ended"}),
    "ended": frozenset(),
}
_REASON_CATEGORIES = {
    "suspended": frozenset({"temporary_leave", "access_review", "policy_review"}),
    "ended": frozenset({"left", "contract_ended", "transfer", "onboarding_cancelled"}),
}

def transition_membership(store, *, business_id: str, venue_id: str, membership_id: str,
                          expected_revision: int, target_state: str, event_id: str,
                          actor_id: str, occurred_at: datetime,
                          reason_category: str | None = None) -> dict:
    """Apply one lifecycle transition atomically or raise on stale/invalid input.

    event_id is the idempotency key. A replay is accepted only while the
    membership is still at the revision produced by that event; otherwise it
    fails closed rather than returning a misleading newer snapshot.
    """
    for name, value in (("business_id", business_id), ("venue_id", venue_id),
                        ("membership_id", membership_id), ("event_id", event_id),
                        ("actor_id", actor_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} required")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    if target_state not in _ALLOWED:
        raise ValueError("invalid target membership state")
    if not isinstance(occurred_at, datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("timezone-aware server timestamp required")
    if target_state in _REASON_CATEGORIES:
        if reason_category not in _REASON_CATEGORIES[target_state]:
            raise ValueError("approved reason category required")
    elif reason_category is not None:
        raise ValueError("reason category is not applicable to this transition")

    timestamp = occurred_at.astimezone(timezone.utc).isoformat()
    conn = store.connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        prior_event = conn.execute(
            """SELECT membership_id,business_id,venue_id,to_state,revision,actor_id,
                      occurred_at,reason_category
               FROM staff_membership_events WHERE event_id=?""", (event_id,)
        ).fetchone()
        if prior_event is not None:
            same_request = (
                prior_event["membership_id"] == membership_id
                and prior_event["business_id"] == business_id
                and prior_event["venue_id"] == venue_id
                and prior_event["to_state"] == target_state
                and prior_event["actor_id"] == actor_id
                and prior_event["occurred_at"] == timestamp
                and prior_event["reason_category"] == reason_category
            )
            row = conn.execute(
                """SELECT membership_id,business_id,venue_id,staff_identity_id,state,
                          revision,created_at,updated_at FROM staff_venue_memberships
                   WHERE business_id=? AND venue_id=? AND membership_id=?""",
                (business_id, venue_id, membership_id),
            ).fetchone()
            if not same_request or row is None or row["revision"] != prior_event["revision"]:
                raise MembershipConflict("event id already used or replay is no longer current")
            conn.commit()
            return dict(row)

        row = conn.execute(
            """SELECT membership_id,business_id,venue_id,staff_identity_id,state,
                      revision,created_at,updated_at FROM staff_venue_memberships
               WHERE business_id=? AND venue_id=? AND membership_id=?""",
            (business_id, venue_id, membership_id),
        ).fetchone()
        if row is None:
            raise MembershipConflict("membership not found in authorized scope")
        if row["revision"] != expected_revision:
            raise MembershipConflict("membership revision conflict")
        if target_state not in _ALLOWED[row["state"]]:
            raise ValueError("unsupported membership state transition")

        next_revision = expected_revision + 1
        changed = conn.execute(
            """UPDATE staff_venue_memberships
               SET state=?,revision=?,updated_at=?
               WHERE business_id=? AND venue_id=? AND membership_id=? AND revision=?""",
            (target_state, next_revision, timestamp, business_id, venue_id,
             membership_id, expected_revision),
        ).rowcount
        if changed != 1:
            raise MembershipConflict("membership revision conflict")
        conn.execute(
            """INSERT INTO staff_membership_events
               (event_id,membership_id,business_id,venue_id,from_state,to_state,
                revision,actor_id,occurred_at,reason_category)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (event_id, membership_id, business_id, venue_id, row["state"],
             target_state, next_revision, actor_id, timestamp, reason_category),
        )
        updated = conn.execute(
            """SELECT membership_id,business_id,venue_id,staff_identity_id,state,
                      revision,created_at,updated_at FROM staff_venue_memberships
               WHERE business_id=? AND venue_id=? AND membership_id=?""",
            (business_id, venue_id, membership_id),
        ).fetchone()
        conn.commit()
        return dict(updated)
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()
