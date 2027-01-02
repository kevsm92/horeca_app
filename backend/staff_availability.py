"""Venue-scoped staff availability requests (domain-only; no HTTP exposure).

Availability is a preference, never a published shift or a clock/presence event.
Callers must persist the returned request and event atomically and enforce
idempotency on event_id. Event instants are normalized to UTC while the venue's
IANA timezone is retained separately for calendar interpretation and display.
"""
from datetime import timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

STATUSES = frozenset({"pending", "accepted", "declined", "withdrawn"})
AVAILABILITY_KINDS = frozenset({"unavailable", "preferred"})
REVIEW_CAPABILITY = "staff.availability.review"


def submit_availability(*, venue_id, staff_id, principal, starts_at, ends_at,
                        request_id, event_id, occurred_at,
                        kind="unavailable", venue_timezone="UTC"):
    """Create a pending availability constraint for the authenticated employee."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not venue_id or venue_id != getattr(principal, "venue_id", None):
        raise PermissionError("venue scope mismatch")
    if staff_id != getattr(principal, "staff_id", None):
        raise PermissionError("employees may submit only their own availability")
    if not all(isinstance(v, str) and v.strip() for v in (staff_id, request_id, event_id)):
        raise ValueError("stable identifiers required")
    if kind not in AVAILABILITY_KINDS:
        raise ValueError("kind must be unavailable or preferred")
    if not isinstance(venue_timezone, str) or not venue_timezone.strip():
        raise ValueError("venue IANA timezone required")
    try:
        ZoneInfo(venue_timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("unknown venue IANA timezone") from None
    for value in (starts_at, ends_at, occurred_at):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timezone-aware timestamps required")
    # ZoneInfo permits construction of nonexistent wall times in a DST gap.
    # Require a UTC round-trip to preserve wall time and fold; this rejects
    # gaps while retaining either explicitly selected occurrence in a fold.
    for value in (starts_at, ends_at, occurred_at):
        round_trip = value.astimezone(timezone.utc).astimezone(value.tzinfo)
        if (round_trip.replace(tzinfo=None) != value.replace(tzinfo=None)
                or round_trip.fold != value.fold):
            raise ValueError("nonexistent or unresolved local timestamp")
    start, end = starts_at.astimezone(timezone.utc), ends_at.astimezone(timezone.utc)
    if end <= start:
        raise ValueError("availability interval must be positive")
    if (end - start).total_seconds() > 31 * 86400:
        raise ValueError("availability interval exceeds 31 days")
    request = {
        "request_id": request_id, "venue_id": venue_id, "staff_id": staff_id,
        "kind": kind, "starts_at": start.isoformat(), "ends_at": end.isoformat(),
        "timezone": venue_timezone, "status": "pending", "revision": 1,
    }
    event = {
        "event_id": event_id, "request_id": request_id, "venue_id": venue_id,
        "staff_id": staff_id, "kind": kind, "action": "submitted",
        "actor_id": getattr(principal, "actor_id", None),
        "occurred_at": occurred_at.astimezone(timezone.utc).isoformat(),
        "revision": 1,
    }
    if not event["actor_id"]:
        raise PermissionError("authenticated actor identity required")
    return request, event


def review_availability(*, request, principal, decision, expected_revision,
                        event_id, occurred_at):
    """Manager decision with venue RBAC and optimistic concurrency."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if principal.venue_id != request.get("venue_id"):
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("manager role required")
    if REVIEW_CAPABILITY not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("availability review capability required")
    if getattr(principal, "staff_id", None) == request.get("staff_id"):
        raise PermissionError("request owner cannot review their own availability")
    if decision not in ("accepted", "declined"):
        raise ValueError("decision must be accepted or declined")
    revision = request.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("invalid request revision")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    if expected_revision != revision:
        raise RuntimeError("availability revision conflict")
    if request.get("status") != "pending":
        raise ValueError("only pending requests may be reviewed")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("timezone-aware server timestamp required")
    actor_id = getattr(principal, "actor_id", None)
    if not actor_id:
        raise PermissionError("authenticated actor identity required")
    updated = dict(request, status=decision, revision=revision + 1)
    event = {
        "event_id": event_id, "request_id": request["request_id"],
        "venue_id": request["venue_id"], "staff_id": request["staff_id"],
        "action": decision, "actor_id": actor_id,
        "occurred_at": occurred_at.astimezone(timezone.utc).isoformat(),
        "revision": revision + 1,
    }
    return updated, event


def withdraw_availability(*, request, principal, expected_revision, event_id,
                          occurred_at):
    """Employee may withdraw own pending request; reviewed requests are immutable."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if principal.venue_id != request.get("venue_id"):
        raise PermissionError("venue scope mismatch")
    if principal.staff_id != request.get("staff_id"):
        raise PermissionError("employees may withdraw only their own request")
    revision = request.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("invalid request revision")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 1:
        raise ValueError("expected revision must be a positive integer")
    if expected_revision != revision:
        raise RuntimeError("availability revision conflict")
    if request.get("status") != "pending":
        raise ValueError("only pending requests may be withdrawn")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event id required")
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("timezone-aware server timestamp required")
    updated = dict(request, status="withdrawn", revision=revision + 1)
    event = {
        "event_id": event_id, "request_id": request["request_id"],
        "venue_id": request["venue_id"], "staff_id": request["staff_id"],
        "action": "withdrawn", "actor_id": principal.actor_id,
        "occurred_at": occurred_at.astimezone(timezone.utc).isoformat(),
        "revision": revision + 1,
    }
    return updated, event
