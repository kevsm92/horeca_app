"""Transactional persistence for the offering employee's shift-swap withdrawal.

Uses the canonical shift_swap_offers row and a separate append-only withdrawal
ledger so the existing recipient-retraction event constraint is unchanged.
Offline domain storage only: no HTTP route, roster mutation, or notification.
"""
import json

from employee_shift_swap_offer import withdraw_offer


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS shift_swap_sender_withdrawals (
        event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
        venue_id TEXT NOT NULL,
        offer_id TEXT NOT NULL,
        actor_id TEXT NOT NULL,
        withdrawn_at TEXT NOT NULL,
        payload TEXT NOT NULL,
        UNIQUE(venue_id, offer_id),
        FOREIGN KEY (venue_id, offer_id)
            REFERENCES shift_swap_offers(venue_id, offer_id) ON DELETE RESTRICT
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_sender_withdrawals_no_update
        BEFORE UPDATE ON shift_swap_sender_withdrawals BEGIN
        SELECT RAISE(ABORT, 'sender withdrawal events are append-only');
    END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_sender_withdrawals_no_delete
        BEFORE DELETE ON shift_swap_sender_withdrawals BEGIN
        SELECT RAISE(ABORT, 'sender withdrawal events are retained for audit');
    END""")


def withdraw_sender_offer(db, *, principal, offer_id, expected_roster_revision,
                          withdrawn_at, event_id):
    """Withdraw own offer before manager approval; event and projection commit together."""
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    venue = getattr(principal, "venue_id", None)
    staff = getattr(principal, "staff_id", None)
    if (not getattr(principal, "authenticated", False)
            or not isinstance(venue, str) or not venue
            or not isinstance(staff, str) or not staff):
        raise PermissionError("authenticated trusted employee identity required")

    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute(
            "SELECT status, roster_revision, payload FROM shift_swap_offers "
            "WHERE venue_id=? AND offer_id=?",
            (venue, offer_id),
        ).fetchone()
        if row is None:
            raise LookupError("offer not found")
        status, revision, raw = row
        if status not in ("pending_recipient", "pending_manager"):
            raise ValueError("offer is no longer withdrawable")
        if type(expected_roster_revision) is not int or revision != expected_roster_revision:
            raise ValueError("stale roster revision")
        offer = json.loads(raw)
        updated = withdraw_offer(
            offer=offer, principal=principal, withdrawn_at=withdrawn_at
        )
        event = {
            "event_id": event_id,
            "venue_id": venue,
            "offer_id": offer_id,
            "actor_id": updated["withdrawn_by_actor_id"],
            "withdrawn_at": updated["withdrawn_at_utc"],
            "status": "withdrawn",
        }
        db.execute(
            "INSERT INTO shift_swap_sender_withdrawals "
            "(event_id, venue_id, offer_id, actor_id, withdrawn_at, payload) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (event_id, venue, offer_id, event["actor_id"], event["withdrawn_at"],
             json.dumps(event, sort_keys=True, separators=(",", ":"))),
        )
        cursor = db.execute(
            "UPDATE shift_swap_offers SET status='withdrawn', payload=? "
            "WHERE venue_id=? AND offer_id=? AND status=? AND roster_revision=?",
            (json.dumps(updated, sort_keys=True, separators=(",", ":")),
             venue, offer_id, status, expected_roster_revision),
        )
        if cursor.rowcount != 1:
            raise ValueError("offer changed concurrently")
        db.commit()
        return updated
    except Exception:
        db.rollback()
        raise
