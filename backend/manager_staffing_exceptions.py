"""Aggregate manager-only staffing exceptions from a trusted offline projection.

Caller must load the working_now snapshot from server-side venue-scoped storage.
This is not an HTTP endpoint; never accept arbitrary client-supplied snapshots.
No individual employee scoring or automated sanctions.
"""


def staffing_exceptions(*, principal, snapshot):
    """Distinguish unknown kiosk presence from a recorded clock-out."""
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authentication required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip() or snapshot.get("venue_id") != venue:
        raise PermissionError("trusted venue mismatch")
    if snapshot.get("source") != "trusted_kiosk_and_roster":
        raise ValueError("trusted roster/presence projection required")
    counts = {
        "scheduled_clocked_in": 0,
        "scheduled_clocked_out_review": 0,
        "scheduled_presence_unknown": 0,
        "unscheduled_clocked_in_review": 0,
    }
    for person in snapshot["staff"]:
        scheduled = person["scheduled_now"]
        presence = person["presence"]
        if not isinstance(scheduled, bool) or presence not in ("clocked_in", "clocked_out", "unknown"):
            raise ValueError("invalid presence projection")
        if scheduled and presence == "clocked_in":
            counts["scheduled_clocked_in"] += 1
        elif scheduled and presence == "clocked_out":
            counts["scheduled_clocked_out_review"] += 1
        elif scheduled and presence == "unknown":
            counts["scheduled_presence_unknown"] += 1
        elif not scheduled and presence == "clocked_in":
            counts["unscheduled_clocked_in_review"] += 1
    return {
        "venue_id": snapshot["venue_id"],
        "as_of": snapshot["as_of"],
        "source": "trusted_roster_and_kiosk_events",
        "counts": counts,
        "review_only": True,
        "automatic_sanctions": False,
        "note": "Counts prompt human verification, not attendance or misconduct determinations.",
    }
