"""SQLite append-only persistence for recipient shift-swap retraction.

Offline domain storage only; callers must supply the trusted session principal.
No HTTP route, roster mutation, or notification side effect is provided.
"""
import json
import sqlite3

from employee_shift_swap_offer import retract_recipient_acceptance


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS shift_swap_offers (
        venue_id TEXT NOT NULL,
        offer_id TEXT NOT NULL,
        status TEXT NOT NULL,
        roster_revision INTEGER NOT NULL CHECK(roster_revision >= 1),
        payload TEXT NOT NULL,
        PRIMARY KEY (venue_id, offer_id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS shift_swap_events (
        event_id TEXT PRIMARY KEY,
        venue_id TEXT NOT NULL,
        offer_id TEXT NOT NULL,
        event_type TEXT NOT NULL CHECK(event_type IN ('offer_created', 'recipient_retracted')),
        actor_id TEXT NOT NULL,
        occurred_at TEXT NOT NULL,
        payload TEXT NOT NULL,
        FOREIGN KEY (venue_id, offer_id) REFERENCES shift_swap_offers(venue_id, offer_id)
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_events_no_update
        BEFORE UPDATE ON shift_swap_events BEGIN
        SELECT RAISE(ABORT, 'shift swap events are append-only');
    END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_events_no_delete
        BEFORE DELETE ON shift_swap_events BEGIN
        SELECT RAISE(ABORT, 'shift swap events are append-only');
    END""")


def _transaction(db):
    db.execute("BEGIN IMMEDIATE")


def create_offer(db, *, offer, event_id):
    if not isinstance(offer, dict) or offer.get("status") != "pending_recipient":
        raise ValueError("a pending recipient offer is required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    venue, offer_id = offer.get("venue_id"), offer.get("id")
    revision = offer.get("roster_revision")
    if not isinstance(venue, str) or not venue.strip() or not isinstance(offer_id, str) or not offer_id.strip():
        raise ValueError("venue and offer identity required")
    if type(revision) is not int or revision < 1:
        raise ValueError("invalid roster revision")
    actor = offer.get("offered_by_staff_id")
    created = offer.get("created_at_utc")
    if not isinstance(actor, str) or not actor.strip() or not isinstance(created, str):
        raise ValueError("offer provenance required")
    encoded = json.dumps(offer, sort_keys=True, separators=(",", ":"))
    _transaction(db)
    try:
        db.execute("INSERT INTO shift_swap_offers VALUES (?, ?, ?, ?, ?)",
                   (venue, offer_id, "pending_recipient", revision, encoded))
        db.execute("INSERT INTO shift_swap_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (event_id, venue, offer_id, "offer_created", actor, created, encoded))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return dict(offer)


def read_offer(db, *, principal, offer_id):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue = getattr(principal, "venue_id", None)
    staff = getattr(principal, "staff_id", None)
    if not isinstance(venue, str) or not venue or not isinstance(staff, str) or not staff:
        raise PermissionError("trusted venue and employee identity required")
    row = db.execute(
        "SELECT payload FROM shift_swap_offers WHERE venue_id=? AND offer_id=?",
        (venue, offer_id),
    ).fetchone()
    if row is None:
        raise LookupError("offer not found")
    offer = json.loads(row[0])
    if staff not in (offer.get("offered_by_staff_id"), offer.get("recipient_staff_id")):
        raise PermissionError("offer is not visible to this employee")
    return offer


def retract_recipient_acceptance(db, *, principal, offer_id, expected_roster_revision,
                                 retracted_at, event_id):
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    venue = getattr(principal, "venue_id", None)
    staff = getattr(principal, "staff_id", None)
    if not getattr(principal, "authenticated", False) or not isinstance(venue, str) or not venue or not isinstance(staff, str) or not staff:
        raise PermissionError("authenticated trusted employee identity required")
    _transaction(db)
    try:
        row = db.execute(
            "SELECT status, roster_revision, payload FROM shift_swap_offers WHERE venue_id=? AND offer_id=?",
            (venue, offer_id),
        ).fetchone()
        if row is None:
            raise LookupError("offer not found")
        status, revision, raw = row
        offer = json.loads(raw)
        if status != "pending_manager" or revision != expected_roster_revision:
            raise ValueError("offer is no longer awaiting this roster revision")
        updated = retract_recipient_acceptance_domain(
            offer=offer, principal=principal,
            expected_roster_revision=expected_roster_revision,
            retracted_at=retracted_at,
        )
        event_payload = json.dumps(updated["recipient_retraction"], sort_keys=True, separators=(",", ":"))
        db.execute("INSERT INTO shift_swap_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (event_id, venue, offer_id, "recipient_retracted",
                    updated["recipient_retraction"]["actor_id"],
                    updated["recipient_retraction"]["retracted_at_utc"], event_payload))
        cursor = db.execute(
            "UPDATE shift_swap_offers SET status=?, payload=? "
            "WHERE venue_id=? AND offer_id=? AND status='pending_manager' AND roster_revision=?",
            ("recipient_retracted", json.dumps(updated, sort_keys=True, separators=(",", ":")),
             venue, offer_id, expected_roster_revision),
        )
        if cursor.rowcount != 1:
            raise ValueError("offer changed concurrently")
        db.commit()
        return updated
    except Exception:
        db.rollback()
        raise


# Alias the pure domain transition to keep the public store function distinct.
from employee_shift_swap_offer import retract_recipient_acceptance as retract_recipient_acceptance_domain
