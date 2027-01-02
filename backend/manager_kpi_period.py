"""Resolve dashboard reporting windows in the venue's local calendar.

Windows are half-open [start, end) and are converted to UTC only after local
calendar boundaries have been constructed, preserving DST-short/long days.
"""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def reporting_window(*, range_name: str, anchor_date: date, timezone_name: str):
    if range_name not in {"day", "week", "month"}:
        raise ValueError("unsupported reporting range")
    if isinstance(anchor_date, datetime) or not isinstance(anchor_date, date):
        raise ValueError("anchor_date must be a calendar date")
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, TypeError):
        raise ValueError("unknown venue timezone") from None

    if range_name == "day":
        first = anchor_date
        after = first + timedelta(days=1)
    elif range_name == "week":
        first = anchor_date - timedelta(days=anchor_date.weekday())
        after = first + timedelta(days=7)
    else:
        first = anchor_date.replace(day=1)
        after = first.replace(year=first.year + (first.month == 12), month=1 if first.month == 12 else first.month + 1)

    start_local = datetime.combine(first, time.min, tzinfo=zone)
    end_local = datetime.combine(after, time.min, tzinfo=zone)
    return {
        "timezone": timezone_name,
        "period_start": start_local.astimezone(timezone.utc),
        "period_end": end_local.astimezone(timezone.utc),
        "local_start_date": first,
        "local_end_date_exclusive": after,
    }
