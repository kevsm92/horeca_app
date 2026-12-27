"""Employee-initiated shift-swap offer workflow; never mutates a roster."""
from datetime import datetime


def create_offer(*, principal, publication, shift, recipient_staff_id, expected_revision, offer_id, created_at):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue = getattr(principal, "venue_id", None)
    staff = getattr(principal, "staff_id", None)
    if not isinstance(venue, str) or not venue or not isinstance(staff, str) or not staff:
        raise PermissionError("trusted venue and staff identity required")
    if not isinstance(publication, dict) or publication.get("venue_id") != venue or publication.get("status") != "published":
        raise PermissionError("published roster in employee venue required")
    revision = publication.get("revision")
    if type(revision) is not int or revision < 1 or type(expected_revision) is not int or expected_revision != revision:
        raise ValueError("stale or invalid roster revision")
    if not isinstance(shift, dict) or shift.get("venue_id") != venue or shift.get("staff_id") != staff:
        raise PermissionError("only an employee's own venue shift may be offered")
    if not isinstance(shift.get("id"), str) or not shift["id"]:
        raise ValueError("shift id required")
    if not isinstance(recipient_staff_id, str) or not recipient_staff_id or recipient_staff_id == staff:
        raise ValueError("a different recipient is required")
    if not isinstance(offer_id, str) or not offer_id:
        raise ValueError("offer id required")
    if not isinstance(created_at, datetime) or created_at.tzinfo is None or created_at.utcoffset() is None:
        raise ValueError("timezone-aware creation timestamp required")
    return {"id": offer_id, "venue_id": venue, "shift_id": shift["id"],
            "offered_by_staff_id": staff, "recipient_staff_id": recipient_staff_id,
            "roster_revision": revision, "status": "pending_recipient",
            "created_at_utc": created_at.isoformat(), "manager_review_required": True,
            "roster_mutated": False, "notifications_sent": False}


def respond_to_offer(*, offer, principal, decision, expected_roster_revision, responded_at):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(offer, dict) or getattr(principal, "venue_id", None) != offer.get("venue_id"):
        raise PermissionError("cross-venue offer")
    if getattr(principal, "staff_id", None) != offer.get("recipient_staff_id"):
        raise PermissionError("only the named recipient may respond")
    if offer.get("status") != "pending_recipient":
        raise ValueError("offer is not awaiting recipient response")
    if type(expected_roster_revision) is not int or expected_roster_revision != offer.get("roster_revision"):
        raise ValueError("stale roster revision")
    if decision not in ("accept", "decline"):
        raise ValueError("decision must be accept or decline")
    if not isinstance(responded_at, datetime) or responded_at.tzinfo is None or responded_at.utcoffset() is None:
        raise ValueError("timezone-aware response timestamp required")
    return {**offer, "status": "pending_manager" if decision == "accept" else "declined",
            "recipient_decision": decision, "responded_at_utc": responded_at.isoformat(),
            "manager_review_required": decision == "accept", "roster_mutated": False}


def review_offer(*, offer, principal, decision, expected_roster_revision, reviewed_at):
    """Manager approves/rejects a recipient-accepted offer without editing shifts."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(offer, dict) or getattr(principal, "venue_id", None) != offer.get("venue_id"):
        raise PermissionError("cross-venue offer")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("manager role required")
    if "staff.shift_swap.review" not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("shift-swap review capability required")
    if getattr(principal, "staff_id", None) in (offer.get("offered_by_staff_id"), offer.get("recipient_staff_id")):
        raise PermissionError("swap participants cannot approve their own offer")
    if offer.get("status") != "pending_manager" or offer.get("manager_review_required") is not True:
        raise ValueError("offer is not awaiting manager review")
    if type(expected_roster_revision) is not int or expected_roster_revision != offer.get("roster_revision"):
        raise ValueError("stale roster revision")
    if decision not in ("approve", "reject"):
        raise ValueError("decision must be approve or reject")
    if not isinstance(reviewed_at, datetime) or reviewed_at.tzinfo is None or reviewed_at.utcoffset() is None:
        raise ValueError("timezone-aware review timestamp required")
    return {
        **offer,
        "status": "manager_approved_pending_roster_change" if decision == "approve" else "manager_rejected",
        "manager_decision": decision,
        "manager_actor_id": principal.actor_id,
        "manager_reviewed_at_utc": reviewed_at.isoformat(),
        "manager_review_required": False,
        "roster_mutated": False,
        "notifications_sent": False,
    }


def withdraw_offer(*, offer, principal, withdrawn_at):
    """Allow the offering employee to withdraw before manager approval.

    This is a domain transition only. Persistence must append an audit event
    transactionally; it never edits a roster or sends a notification.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(offer, dict) or getattr(principal, "venue_id", None) != offer.get("venue_id"):
        raise PermissionError("cross-venue offer")
    if getattr(principal, "staff_id", None) != offer.get("offered_by_staff_id"):
        raise PermissionError("only the offering employee may withdraw")
    if offer.get("status") not in ("pending_recipient", "pending_manager"):
        raise ValueError("offer is not withdrawable")
    if not isinstance(withdrawn_at, datetime) or withdrawn_at.tzinfo is None or withdrawn_at.utcoffset() is None:
        raise ValueError("timezone-aware withdrawal timestamp required")
    created = offer.get("created_at_utc")
    if not isinstance(created, str):
        raise ValueError("offer creation timestamp required")
    try:
        created_at = datetime.fromisoformat(created.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("invalid offer creation timestamp") from None
    if created_at.tzinfo is None or created_at.utcoffset() is None or withdrawn_at < created_at:
        raise ValueError("withdrawal cannot precede offer creation")
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("authenticated actor identity required")
    return {**offer, "status": "withdrawn", "withdrawn_by_actor_id": actor_id,
            "withdrawn_at_utc": withdrawn_at.isoformat(),
            "manager_review_required": False, "roster_mutated": False,
            "notifications_sent": False}


def retract_recipient_acceptance(*, offer, principal, expected_roster_revision, retracted_at):
    """Let the named recipient retract acceptance before manager review.

    Pure domain transition only: persistence must append the returned event
    atomically with manager review. It never mutates shifts or sends notices.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(offer, dict) or getattr(principal, "venue_id", None) != offer.get("venue_id"):
        raise PermissionError("cross-venue offer")
    if getattr(principal, "staff_id", None) != offer.get("recipient_staff_id"):
        raise PermissionError("only the named recipient may retract acceptance")
    if offer.get("status") != "pending_manager" or offer.get("recipient_decision") != "accept":
        raise ValueError("accepted offer is not awaiting manager review")
    revision = offer.get("roster_revision")
    if type(expected_roster_revision) is not int or expected_roster_revision != revision:
        raise ValueError("stale roster revision")
    if not isinstance(retracted_at, datetime) or retracted_at.tzinfo is None or retracted_at.utcoffset() is None:
        raise ValueError("timezone-aware retraction timestamp required")
    accepted_raw = offer.get("responded_at_utc")
    if not isinstance(accepted_raw, str):
        raise ValueError("recipient acceptance provenance required")
    try:
        accepted_at = datetime.fromisoformat(accepted_raw.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("invalid recipient acceptance timestamp") from None
    if accepted_at.tzinfo is None or accepted_at.utcoffset() is None or retracted_at < accepted_at:
        raise ValueError("retraction cannot precede acceptance")
    actor_id = getattr(principal, "actor_id", None)
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("authenticated actor identity required")
    return {
        **offer,
        "status": "recipient_retracted",
        "recipient_retraction": {
            "actor_id": actor_id,
            "retracted_at_utc": retracted_at.isoformat(),
            "captured_roster_revision": revision,
        },
        "manager_review_required": False,
        "roster_mutated": False,
        "notifications_sent": False,
    }
