"""Read-only employee inbox for their own shift-swap offers.

Input offers must come from a trusted venue-scoped store. This projection
never exposes another employee's identity and never changes roster state.
"""
from datetime import datetime, timezone


def _timestamp(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be an ISO timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def employee_shift_swap_read(*, principal, offers, generated_at, limit=50):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")
    generated = _timestamp(generated_at, "generated_at")
    if not isinstance(offers, (list, tuple)):
        raise ValueError("offers must be a sequence")

    rows = []
    seen = set()
    for offer in offers:
        if not isinstance(offer, dict):
            raise ValueError("invalid offer record")
        if offer.get("venue_id") != venue_id:
            continue
        sender = offer.get("offered_by_staff_id")
        recipient = offer.get("recipient_staff_id")
        if staff_id not in (sender, recipient):
            continue
        offer_id = offer.get("id")
        shift_id = offer.get("shift_id")
        status = offer.get("status")
        revision = offer.get("roster_revision")
        if not isinstance(offer_id, str) or not offer_id.strip() or offer_id in seen:
            raise ValueError("missing or duplicate offer id")
        seen.add(offer_id)
        if not isinstance(shift_id, str) or not shift_id.strip():
            raise ValueError("shift id required")
        if status not in {
            "pending_recipient", "pending_manager", "declined", "withdrawn",
            "recipient_retracted", "manager_approved_pending_roster_change", "manager_rejected",
        }:
            raise ValueError("invalid offer status")
        if type(revision) is not int or revision < 1:
            raise ValueError("invalid roster revision")
        created = _timestamp(offer.get("created_at_utc"), "created_at_utc")
        if created > generated:
            raise ValueError("offer creation cannot be after projection time")
        direction = "outgoing" if sender == staff_id else "incoming"
        rows.append({
            "offer_id": offer_id,
            "shift_id": shift_id,
            "direction": direction,
            "status": status,
            "roster_revision": revision,
            "created_at": created.isoformat(),
        })

    rows.sort(key=lambda item: (item["created_at"], item["offer_id"]), reverse=True)
    return {
        "offers": rows[:limit],
        "count": min(len(rows), limit),
        "generated_at": generated.isoformat(),
        "data_scope": "own_incoming_and_outgoing_shift_swap_offers",
        "roster_mutated": False,
        "notifications_sent": False,
    }
