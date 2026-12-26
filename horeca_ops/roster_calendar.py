"""Date-only calendar helpers for the manager's Monday–Sunday roster view.

Convert instants into the venue timezone before selecting the roster week.
No host-local timezone assumptions are made by these helpers.
"""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def week_window(anchor: date) -> tuple[date, date]:
    """Return the inclusive Monday and Sunday dates containing *anchor*."""
    if not isinstance(anchor, date) or isinstance(anchor, datetime):
        raise TypeError("anchor must be a date, not a datetime")
    monday = anchor - timedelta(days=anchor.weekday())
    return monday, monday + timedelta(days=6)


def week_dates(anchor: date) -> tuple[date, ...]:
    """Return the seven dates in the Monday–Sunday roster week."""
    monday, _ = week_window(anchor)
    return tuple(monday + timedelta(days=offset) for offset in range(7))


def venue_week_window(instant: datetime, venue_timezone: str) -> tuple[date, date]:
    """Resolve an aware instant to its venue-local Monday–Sunday calendar week.

    The caller must supply an IANA timezone configured for the venue. Naive
    timestamps are rejected; an unknown timezone is surfaced rather than
    silently falling back to the server timezone.
    """
    if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("instant must be timezone-aware")
    if not isinstance(venue_timezone, str) or not venue_timezone.strip():
        raise ValueError("venue_timezone must be a non-empty IANA timezone")
    try:
        zone = ZoneInfo(venue_timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("venue_timezone must be a valid IANA timezone") from exc
    return week_window(instant.astimezone(zone).date())
