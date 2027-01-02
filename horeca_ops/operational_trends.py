"""Privacy-conscious daily KPI trend projection for manager analytics.

Inputs are already venue-authorized aggregates; this module never queries
records or exposes employee-level rows. Missing days remain unavailable.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True)
class DailyPoint:
    day: str
    value: int | None
    status: str


def project_daily_trend(*, daily_totals, start_day: date, end_day: date, venue_timezone: str):
    """Project one aggregate integer metric per venue-local calendar day.

    daily_totals maps ISO local dates to nonnegative integer aggregates or
    None when that day's source is unavailable. Missing keys remain
    unavailable, never zero.
    """
    if not isinstance(start_day, date) or isinstance(start_day, datetime):
        raise ValueError("start_day must be a date")
    if not isinstance(end_day, date) or isinstance(end_day, datetime):
        raise ValueError("end_day must be a date")
    if end_day < start_day or (end_day - start_day).days > 92:
        raise ValueError("range must be ordered and no longer than 93 days")
    if not isinstance(venue_timezone, str) or not venue_timezone:
        raise ValueError("venue timezone required")
    try:
        ZoneInfo(venue_timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("unknown venue timezone") from exc
    if not isinstance(daily_totals, dict):
        raise ValueError("daily_totals must be a mapping")
    allowed = set()
    cursor = start_day
    while cursor <= end_day:
        allowed.add(cursor.isoformat())
        cursor += timedelta(days=1)
    if set(daily_totals) - allowed:
        raise ValueError("daily totals contain out-of-range dates")
    points = []
    cursor = start_day
    while cursor <= end_day:
        key = cursor.isoformat()
        value = daily_totals.get(key)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("daily aggregate must be a nonnegative integer or None")
        points.append(DailyPoint(key, value, "unavailable" if value is None else "available"))
        cursor += timedelta(days=1)
    return tuple(points)
