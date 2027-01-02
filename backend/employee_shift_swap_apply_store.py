"""Atomically apply a manager-approved shift-swap offer to a roster snapshot.

Offline SQLite domain adapter only. Callers must provide a trusted authenticated
manager principal; no HTTP route, notifications, payroll, or external effects.
"""
import json
from datetime import date, datetime, timezone

try:
    from .roster_conflicts import roster_conflicts
except ImportError:  # direct execution from backend/ during local focused tests
    from roster_conflicts import roster_conflicts


def _shift_has_started(shift_start, applied_at):
    """Compare actual instants, including repeated wall times at DST fall-back."""
    return applied_at.astimezone(timezone.utc) >= shift_start.astimezone(timezone.utc)


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS shift_swap_roster_changes (
        event_id TEXT PRIMARY KEY CHECK(length(trim(event_id)) > 0),
        venue_id TEXT NOT NULL,
        offer_id TEXT NOT NULL,
        actor_id TEXT NOT NULL,
        week_start TEXT NOT NULL,
        revision_before INTEGER NOT NULL CHECK(revision_before >= 0),
        revision_after INTEGER NOT NULL CHECK(revision_after = revision_before + 1),
        applied_at TEXT NOT NULL,
        payload TEXT NOT NULL,
        UNIQUE(venue_id, offer_id),
        FOREIGN KEY (venue_id, offer_id)
            REFERENCES shift_swap_offers(venue_id, offer_id) ON DELETE RESTRICT
    )""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_roster_changes_no_update
        BEFORE UPDATE ON shift_swap_roster_changes BEGIN
        SELECT RAISE(ABORT, 'roster change events are append-only');
    END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS shift_swap_roster_changes_no_delete
        BEFORE DELETE ON shift_swap_roster_changes BEGIN
        SELECT RAISE(ABORT, 'roster change events are retained for audit');
    END""")


def apply_approved_offer(db, *, principal, offer_id, week_start,
                         expected_roster_revision, applied_at, event_id):
    """Assign the offered shift to its accepting recipient in one SQLite transaction."""
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if not isinstance(offer_id, str) or not offer_id.strip():
        raise ValueError("offer id required")
    try:
        week = date.fromisoformat(week_start)
    except (TypeError, ValueError):
        raise ValueError("invalid week_start") from None
    if week.weekday() != 0 or week.isoformat() != week_start:
        raise ValueError("canonical Monday required")
    if type(expected_roster_revision) is not int or expected_roster_revision < 0:
        raise ValueError("invalid expected roster revision")
    if not isinstance(applied_at, datetime) or applied_at.tzinfo is None or applied_at.utcoffset() is None:
        raise ValueError("timezone-aware application timestamp required")

    venue = getattr(principal, "venue_id", None)
    actor = getattr(principal, "actor_id", None)
    staff = getattr(principal, "staff_id", None)
    if (not getattr(principal, "authenticated", False)
            or not isinstance(venue, str) or not venue.strip()
            or not isinstance(actor, str) or not actor.strip()
            or not isinstance(staff, str) or not staff.strip()):
        raise PermissionError("authenticated trusted manager identity required")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("manager role required")
    if "staff.shift_swap.review" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("shift-swap review capability required")

    db.execute("BEGIN IMMEDIATE")
    try:
        offer_row = db.execute(
            "SELECT status, roster_revision, payload FROM shift_swap_offers "
            "WHERE venue_id=? AND offer_id=?", (venue, offer_id)
        ).fetchone()
        if offer_row is None:
            raise LookupError("offer not found")
        status, offer_revision, raw_offer = offer_row
        offer = json.loads(raw_offer)
        if status != "manager_approved_pending_roster_change":
            raise ValueError("offer is not approved and awaiting roster change")
        if (offer.get("manager_decision") != "approve"
                or offer.get("recipient_decision") != "accept"
                or offer.get("roster_mutated") is not False):
            raise ValueError("approved offer state is inconsistent")
        if type(offer_revision) is not int or offer_revision != expected_roster_revision:
            raise ValueError("offer roster revision is stale")
        if staff in (offer.get("offered_by_staff_id"), offer.get("recipient_staff_id")):
            raise PermissionError("swap participants cannot apply their own offer")

        review = db.execute(
            "SELECT decision, actor_id, reviewed_at FROM shift_swap_manager_reviews "
            "WHERE venue_id=? AND offer_id=?", (venue, offer_id)
        ).fetchone()
        if review is None or review[0] != "approve":
            raise ValueError("persisted manager approval required")
        try:
            reviewed_at = datetime.fromisoformat(review[2].replace("Z", "+00:00"))
        except (AttributeError, ValueError):
            raise ValueError("invalid manager review timestamp") from None
        if reviewed_at.tzinfo is None or reviewed_at.utcoffset() is None or applied_at < reviewed_at:
            raise ValueError("roster change cannot precede manager approval")

        snapshot_row = db.execute(
            "SELECT revision, payload FROM roster_snapshots WHERE venue_id=? AND week_start=?",
            (venue, week_start)
        ).fetchone()
        if snapshot_row is None:
            raise LookupError("roster snapshot not found")
        revision, raw_snapshot = snapshot_row
        if type(revision) is not int or revision != expected_roster_revision:
            raise ValueError("stale roster revision")
        snapshot = json.loads(raw_snapshot)
        if not isinstance(snapshot, dict) or snapshot.get("venue_id") != venue:
            raise PermissionError("roster venue mismatch")
        shifts = snapshot.get("shifts")
        if not isinstance(shifts, list) or any(
            not isinstance(item, dict) or item.get("venue_id") != venue for item in shifts
        ):
            raise ValueError("invalid or cross-venue roster shifts")

        shift_id = offer.get("shift_id")
        offered_by = offer.get("offered_by_staff_id")
        recipient = offer.get("recipient_staff_id")
        if not all(isinstance(value, str) and value.strip()
                   for value in (shift_id, offered_by, recipient)) or offered_by == recipient:
            raise ValueError("offer shift and participant identities required")
        matches = [item for item in shifts if item.get("id") == shift_id]
        if len(matches) != 1 or matches[0].get("staff_id") != offered_by:
            raise ValueError("offered shift no longer belongs to the offering employee")
        # A delayed approval must never reassign a shift after its start instant.
        # UTC normalization is required: same-ZoneInfo datetime comparisons can
        # otherwise collapse the two occurrences of a repeated DST wall time.
        raw_start = matches[0].get("start_utc")
        try:
            shift_start = (datetime.fromisoformat(raw_start.replace("Z", "+00:00"))
                           if isinstance(raw_start, str) else raw_start)
        except (TypeError, ValueError):
            raise ValueError("invalid roster shift interval") from None
        if (not isinstance(shift_start, datetime) or shift_start.tzinfo is None
                or shift_start.utcoffset() is None):
            raise ValueError("invalid roster shift interval")
        if _shift_has_started(shift_start, applied_at):
            raise ValueError("shift has already started")

        changed = [dict(item) for item in shifts]
        target = next(item for item in changed if item.get("id") == shift_id)
        target["staff_id"] = recipient
        parsed = []
        for item in changed:
            try:
                start = (datetime.fromisoformat(item["start_utc"].replace("Z", "+00:00"))
                         if isinstance(item.get("start_utc"), str) else item["start_utc"])
                end = (datetime.fromisoformat(item["end_utc"].replace("Z", "+00:00"))
                       if isinstance(item.get("end_utc"), str) else item["end_utc"])
            except (KeyError, TypeError, ValueError):
                raise ValueError("invalid roster shift interval") from None
            if (not isinstance(start, datetime) or not isinstance(end, datetime)
                    or start.tzinfo is None or start.utcoffset() is None
                    or end.tzinfo is None or end.utcoffset() is None or end <= start):
                raise ValueError("invalid roster shift interval")
            parsed.append({**item, "start_utc": start, "end_utc": end})
        if roster_conflicts(parsed, venue)["conflicts"]:
            raise ValueError("approved shift transfer creates roster overlap")

        updated_snapshot = {**snapshot, "shifts": changed}
        encoded_snapshot = json.dumps(updated_snapshot, sort_keys=True, separators=(",", ":"))
        event = {
            "event_id": event_id, "venue_id": venue, "offer_id": offer_id,
            "actor_id": actor, "week_start": week_start,
            "shift_id": shift_id, "from_staff_id": offered_by,
            "to_staff_id": recipient, "revision_before": revision,
            "revision_after": revision + 1,
            "applied_at": applied_at.astimezone(timezone.utc).isoformat(),
        }
        db.execute(
            "INSERT INTO shift_swap_roster_changes "
            "(event_id, venue_id, offer_id, actor_id, week_start, revision_before, revision_after, applied_at, payload) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (event_id, venue, offer_id, actor, week_start, revision, revision + 1,
             event["applied_at"], json.dumps(event, sort_keys=True, separators=(",", ":"))),
        )
        cursor = db.execute(
            "UPDATE roster_snapshots SET revision=revision+1, payload=? "
            "WHERE venue_id=? AND week_start=? AND revision=?",
            (encoded_snapshot, venue, week_start, expected_roster_revision),
        )
        if cursor.rowcount != 1:
            raise ValueError("roster changed concurrently")
        updated_offer = {
            **offer, "status": "roster_changed", "roster_mutated": True,
            "roster_change_event_id": event_id, "roster_revision_after": revision + 1,
            "notifications_sent": False,
        }
        cursor = db.execute(
            "UPDATE shift_swap_offers SET status='roster_changed', roster_revision=?, payload=? "
            "WHERE venue_id=? AND offer_id=? AND status='manager_approved_pending_roster_change' AND roster_revision=?",
            (revision + 1, json.dumps(updated_offer, sort_keys=True, separators=(",", ":")),
             venue, offer_id, expected_roster_revision),
        )
        if cursor.rowcount != 1:
            raise ValueError("offer changed concurrently")
        db.commit()
        return updated_offer
    except Exception:
        db.rollback()
        raise


def apply_approved_offer_from_server_clock(
    db, *, principal, offer_id, week_start, expected_roster_revision,
    event_id, clock=None,
):
    """Apply using this server process's clock, never a browser-supplied time.

    clock is a deterministic test seam; production callers must omit it.
    The lower-level apply_approved_offer remains available to trusted
    internal callers that already own timestamp provenance.
    """
    clock_fn = clock if clock is not None else (lambda: datetime.now(timezone.utc))
    applied_at = clock_fn()
    if (not isinstance(applied_at, datetime) or applied_at.tzinfo is None
            or applied_at.utcoffset() is None):
        raise ValueError("server clock must return a timezone-aware timestamp")
    return apply_approved_offer(
        db, principal=principal, offer_id=offer_id, week_start=week_start,
        expected_roster_revision=expected_roster_revision,
        applied_at=applied_at, event_id=event_id,
    )
