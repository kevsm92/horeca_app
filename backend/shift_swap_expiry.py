"""Pure temporal predicate for pending employee shift-swap offer expiry.

Persistence, trusted server-clock acquisition, and audit events belong to the
transactional adapter. This module performs no I/O and never changes an offer.
"""
from datetime import datetime, timezone

_PENDING_STATUSES = frozenset({"pending_recipient", "pending_manager"})
_KNOWN_STATUSES = _PENDING_STATUSES | frozenset({
    "declined", "withdrawn", "recipient_retracted", "manager_rejected",
    "manager_approved_pending_roster_change", "roster_changed", "expired",
})


def _utc_instant(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be a timezone-aware datetime")
    return value.astimezone(timezone.utc)


def offer_is_expired(*, status, expires_at_utc, now):
    """Return whether a pending offer has reached its absolute expiry instant.

    The caller must pass the persisted deadline and a trusted server timestamp.
    At the exact deadline the offer is expired. Non-pending terminal/approved
    states are not expired by this predicate; approved offers use their
    independent roster-application and shift-start guards.
    """
    if status not in _KNOWN_STATUSES:
        raise ValueError("unknown shift-swap offer status")
    if status not in _PENDING_STATUSES:
        return False
    expiry = _utc_instant(expires_at_utc, "expires_at_utc")
    observed = _utc_instant(now, "now")
    return observed >= expiry
