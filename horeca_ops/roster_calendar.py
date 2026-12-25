"""Date-only calendar helpers for the manager's Monday–Sunday roster view.

These helpers deliberately operate on venue-local calendar dates supplied by the
caller. Convert instants into the venue timezone before selecting the anchor date.
"""
from datetime import date, datetime, timedelta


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
