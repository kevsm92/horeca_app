"""Employee-consented shift-swap proposal policy (domain-only, no roster mutation).

Persistence callers must atomically write the returned proposal and event using
an idempotent event_id and compare-and-swap on the proposal revision. The
manager's existing draft swap preview remains a separate final application step.
"""
from datetime import datetime, timezone

_STATES = frozenset({
    "pending_peer_consent", "pending_manager_review", "approved",
    "rejected", "withdrawn",
})


def _aware_utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()


def submit_swap_proposal(*, principal, snapshot, shifts, proposal_id,
                         event_id, offered_shift_id, requested_shift_id,
                         occurred_at):
    """Submit a proposal; neither shift assignment is changed."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    actor_id = getattr(principal, "actor_id", None)
    if not all(isinstance(v, str) and v.strip() for v in (venue_id, staff_id, actor_id)):
        raise PermissionError("trusted venue, staff and actor identities required")
    if not isinstance(snapshot, dict) or snapshot.get("venue_id") != venue_id:
        raise PermissionError("roster venue mismatch")
    if snapshot.get("status") != "published":
        raise ValueError("swap proposals require a published roster")
    if type(snapshot.get("revision")) is not int or snapshot["revision"] < 1:
        raise ValueError("valid published roster revision required")
    if not isinstance(shifts, list) or not isinstance(offered_shift_id, str) or not isinstance(requested_shift_id, str):
        raise ValueError("shift records and stable shift identifiers required")
    if not offered_shift_id or not requested_shift_id or offered_shift_id == requested_shift_id:
        raise ValueError("two distinct shifts are required")
    if not isinstance(proposal_id, str) or not proposal_id.strip() or not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("proposal and event identifiers required")
    if any(not isinstance(s, dict) for s in shifts):
        raise ValueError("invalid shift record")
    by_id = {}
    for shift in shifts:
        sid = shift.get("shift_id")
        if not isinstance(sid, str) or not sid or sid in by_id:
            raise ValueError("missing or duplicate shift identity")
        if shift.get("venue_id") != venue_id:
            raise PermissionError("foreign-venue shift supplied")
        by_id[sid] = shift
    if offered_shift_id not in by_id or requested_shift_id not in by_id:
        raise ValueError("both shifts must exist in the supplied roster")
    offered, requested = by_id[offered_shift_id], by_id[requested_shift_id]
    if offered.get("staff_id") != staff_id:
        raise PermissionError("employee may offer only their own shift")
    peer_staff_id = requested.get("staff_id")
    if not isinstance(peer_staff_id, str) or not peer_staff_id or peer_staff_id == staff_id:
        raise ValueError("requested shift must belong to another employee")
    for shift in (offered, requested):
        if shift.get("status") not in ("published", "scheduled"):
            raise ValueError("only active scheduled shifts may be proposed")
        start = _aware_utc(shift.get("starts_at"), "shift starts_at")
        end = _aware_utc(shift.get("ends_at"), "shift ends_at")
        if datetime.fromisoformat(end) <= datetime.fromisoformat(start):
            raise ValueError("shift interval must be positive")
    occurred = _aware_utc(occurred_at, "occurred_at")
    proposal = {
        "proposal_id": proposal_id, "venue_id": venue_id,
        "offered_shift_id": offered_shift_id,
        "offered_by_staff_id": staff_id,
        "requested_shift_id": requested_shift_id,
        "requested_peer_staff_id": peer_staff_id,
        "roster_revision": snapshot["revision"],
        "status": "pending_peer_consent", "peer_decision": None,
        "manager_decision": None, "revision": 1,
    }
    event = {
        "event_id": event_id, "proposal_id": proposal_id, "venue_id": venue_id,
        "actor_id": actor_id, "action": "submitted",
        "occurred_at_utc": occurred, "revision": 1,
    }
    return proposal, event


def respond_to_swap_proposal(*, proposal, principal, decision,
                             expected_revision, event_id, occurred_at):
    """Only the invited peer may consent/decline; approval still needs manager."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(proposal, dict) or principal.venue_id != proposal.get("venue_id"):
        raise PermissionError("proposal venue mismatch")
    if getattr(principal, "staff_id", None) != proposal.get("requested_peer_staff_id"):
        raise PermissionError("only the invited employee may respond")
    if decision not in ("consent", "decline"):
        raise ValueError("decision must be consent or decline")
    revision = proposal.get("revision")
    if type(revision) is not int or revision < 1 or type(expected_revision) is not int or expected_revision != revision:
        raise RuntimeError("proposal revision conflict")
    if proposal.get("status") != "pending_peer_consent":
        raise ValueError("proposal is not awaiting peer consent")
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("trusted actor identity required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event identifier required")
    occurred = _aware_utc(occurred_at, "occurred_at")
    status = "pending_manager_review" if decision == "consent" else "rejected"
    updated = dict(proposal, status=status, peer_decision=decision, revision=revision + 1)
    event = {
        "event_id": event_id, "proposal_id": proposal["proposal_id"],
        "venue_id": proposal["venue_id"], "actor_id": actor_id,
        "action": "peer_" + decision, "occurred_at_utc": occurred,
        "revision": revision + 1,
    }
    return updated, event


def withdraw_swap_proposal(*, proposal, principal, expected_revision,
                           event_id, occurred_at):
    """Proposer may withdraw only before peer response or manager review."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(proposal, dict) or principal.venue_id != proposal.get("venue_id"):
        raise PermissionError("proposal venue mismatch")
    if getattr(principal, "staff_id", None) != proposal.get("offered_by_staff_id"):
        raise PermissionError("only proposer may withdraw")
    revision = proposal.get("revision")
    if type(revision) is not int or type(expected_revision) is not int or revision != expected_revision:
        raise RuntimeError("proposal revision conflict")
    if proposal.get("status") != "pending_peer_consent":
        raise ValueError("only unanswered proposals may be withdrawn")
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("trusted actor identity required")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event identifier required")
    occurred = _aware_utc(occurred_at, "occurred_at")
    updated = dict(proposal, status="withdrawn", revision=revision + 1)
    event = {
        "event_id": event_id, "proposal_id": proposal["proposal_id"],
        "venue_id": proposal["venue_id"], "actor_id": actor_id,
        "action": "withdrawn", "occurred_at_utc": occurred,
        "revision": revision + 1,
    }
    return updated, event
