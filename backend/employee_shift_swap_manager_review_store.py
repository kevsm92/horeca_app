"""Transactional manager review of accepted shift-swap offers (offline only)."""
import json
from datetime import datetime


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS shift_swap_manager_reviews (
        event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
        venue_id TEXT NOT NULL,
        offer_id TEXT NOT NULL,
        actor_id TEXT NOT NULL,
        decision TEXT NOT NULL CHECK(decision IN ('approve', 'reject')),
        reviewed_at TEXT NOT NULL,
        payload TEXT NOT NULL,
        UNIQUE(venue_id, offer_id),
        FOREIGN KEY (venue_id, offer_id)
            REFERENCES shift_swap_offers(venue_id, offer_id) ON DELETE RESTRICT
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_manager_reviews_no_update
        BEFORE UPDATE ON shift_swap_manager_reviews BEGIN
        SELECT RAISE(ABORT, 'manager review events are append-only');
    END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_manager_reviews_no_delete
        BEFORE DELETE ON shift_swap_manager_reviews BEGIN
        SELECT RAISE(ABORT, 'manager review events are retained for audit');
    END""")


def review_manager_offer(db, *, principal, offer_id, decision,
                         expected_roster_revision, reviewed_at, event_id):
    """Record one manager decision; deliberately does not edit shifts."""
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if decision not in ("approve", "reject"):
        raise ValueError("decision must be approve or reject")
    if not isinstance(reviewed_at, datetime) or reviewed_at.tzinfo is None or reviewed_at.utcoffset() is None:
        raise ValueError("timezone-aware review timestamp required")
    venue = getattr(principal, "venue_id", None)
    staff = getattr(principal, "staff_id", None)
    actor = getattr(principal, "actor_id", None)
    if (not getattr(principal, "authenticated", False)
            or not isinstance(venue, str) or not venue
            or not isinstance(staff, str) or not staff
            or not isinstance(actor, str) or not actor.strip()):
        raise PermissionError("authenticated trusted manager identity required")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("manager role required")
    if "staff.shift_swap.review" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("shift-swap review capability required")

    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute(
            "SELECT status, roster_revision, payload FROM shift_swap_offers "
            "WHERE venue_id=? AND offer_id=?", (venue, offer_id)
        ).fetchone()
        if row is None:
            raise LookupError("offer not found")
        status, revision, raw = row
        offer = json.loads(raw)
        if staff in (offer.get("offered_by_staff_id"), offer.get("recipient_staff_id")):
            raise PermissionError("swap participants cannot approve their own offer")
        if status != "pending_manager" or offer.get("manager_review_required") is not True:
            raise ValueError("offer is not awaiting manager review")
        if type(expected_roster_revision) is not int or revision != expected_roster_revision:
            raise ValueError("stale roster revision")
        accepted_raw = offer.get("responded_at_utc")
        if not isinstance(accepted_raw, str):
            raise ValueError("recipient acceptance provenance required")
        try:
            accepted_at = datetime.fromisoformat(accepted_raw.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("invalid recipient acceptance timestamp") from None
        if accepted_at.tzinfo is None or accepted_at.utcoffset() is None or reviewed_at < accepted_at:
            raise ValueError("review cannot precede recipient acceptance")

        updated = {
            **offer,
            "status": "manager_approved_pending_roster_change" if decision == "approve" else "manager_rejected",
            "manager_decision": decision,
            "manager_actor_id": actor,
            "manager_reviewed_at_utc": reviewed_at.isoformat(),
            "manager_review_required": False,
            "roster_mutated": False,
            "notifications_sent": False,
        }
        event = {"event_id": event_id, "venue_id": venue, "offer_id": offer_id,
                 "actor_id": actor, "decision": decision,
                 "reviewed_at": reviewed_at.isoformat(), "roster_revision": revision}
        db.execute(
            "INSERT INTO shift_swap_manager_reviews "
            "(event_id, venue_id, offer_id, actor_id, decision, reviewed_at, payload) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (event_id, venue, offer_id, actor, decision, reviewed_at.isoformat(),
             json.dumps(event, sort_keys=True, separators=(",", ":"))),
        )
        cursor = db.execute(
            "UPDATE shift_swap_offers SET status=?, payload=? "
            "WHERE venue_id=? AND offer_id=? AND status='pending_manager' AND roster_revision=?",
            (updated["status"], json.dumps(updated, sort_keys=True, separators=(",", ":")),
             venue, offer_id, expected_roster_revision),
        )
        if cursor.rowcount != 1:
            raise ValueError("offer changed concurrently")
        db.commit()
        return updated
    except Exception:
        db.rollback()
        raise
