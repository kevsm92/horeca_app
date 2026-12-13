"""Canonical workforce analytics periods to reduce query-differencing exposure.

Offline policy primitive only; callers must authenticate, authorise and scope by venue.
"""
from datetime import date, timedelta

ALLOWED_GRANULARITIES = frozenset({"week", "month"})


def canonical_period(*, granularity, start_date):
    """Return stable half-open bounds; reject arbitrary overlapping ranges."""
    if granularity not in ALLOWED_GRANULARITIES:
        raise ValueError("unsupported canonical granularity")
    if not isinstance(start_date, date):
        raise ValueError("start_date must be a date")
    if granularity == "week":
        if start_date.weekday() != 0:
            raise ValueError("weekly period must start on Monday")
        end_exclusive = start_date + timedelta(days=7)
    else:
        if start_date.day != 1:
            raise ValueError("monthly period must start on day one")
        year = start_date.year + (1 if start_date.month == 12 else 0)
        month = 1 if start_date.month == 12 else start_date.month + 1
        end_exclusive = date(year, month, 1)
    return {
        "period_id": f"{granularity}:{start_date.isoformat()}",
        "granularity": granularity,
        "start_inclusive": start_date.isoformat(),
        "end_exclusive": end_exclusive.isoformat(),
    }
