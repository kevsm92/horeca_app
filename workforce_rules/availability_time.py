"""Explicit DST handling for recurring venue-local availability windows.

This helper resolves one local wall-clock datetime only when it maps to exactly
one instant. Nonexistent and ambiguous wall times fail closed for human review.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class LocalTimeResolutionError(ValueError):
    """The wall time is invalid, nonexistent, or ambiguous in its venue zone."""


def resolve_unambiguous_local_time(local_value: datetime, timezone_name: str) -> datetime:
    """Return an aware UTC instant; reject naive contract violations and DST folds/gaps."""
    if not isinstance(local_value, datetime) or local_value.tzinfo is not None:
        raise LocalTimeResolutionError("local_value must be a naive wall-clock datetime")
    if not isinstance(timezone_name, str) or not timezone_name.strip():
        raise LocalTimeResolutionError("venue IANA timezone is required")
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise LocalTimeResolutionError("unknown venue IANA timezone") from exc

    candidates = {}
    for fold in (0, 1):
        attached = local_value.replace(tzinfo=zone, fold=fold)
        instant = attached.astimezone(timezone.utc)
        round_trip = instant.astimezone(zone).replace(tzinfo=None)
        if round_trip == local_value:
            candidates[instant] = instant
    if not candidates:
        raise LocalTimeResolutionError("nonexistent local time during DST transition")
    if len(candidates) != 1:
        raise LocalTimeResolutionError("ambiguous local time during DST transition")
    return next(iter(candidates))
