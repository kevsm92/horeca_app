"""Pure temporal policy for expiring pending employee shift-swap offers.

No database, scheduler, HTTP, notification, or roster side effects. Callers must
supply the persisted policy deadline and a trusted server-derived current time.
"""
from datetime import datetime, timezone


def _aware_utc(value, field_name):
    """Parse an aware datetime or ISO-8601 timestamp and normalize it to UTC."""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"{field_name} must be a valid ISO-8601 timestamp") from None
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def shift_swap_offer_is_expired(*, expires_at, now):
    """Return whether a pending offer has reached its persisted expiry instant.

    The deadline is inclusive: at exact equality the offer is expired. Both
    values are compared as UTC instants, not local wall-clock strings. This
    helper deliberately does not choose a deadline or mutate offer state.
    """
    deadline = _aware_utc(expires_at, "expires_at")
    current = _aware_utc(now, "now")
    return current >= deadline
