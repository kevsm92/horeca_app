"""Pure domain validation for venue-scoped weekly staff availability.

This module deliberately does not persist data or infer working/presence status.
Callers must authenticate the employee and derive venue scope server-side.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import time


@dataclass(frozen=True)
class AvailabilityWindow:
    """Recurring local-wall-clock availability; Monday=0 through Sunday=6.

    Overnight windows are rejected. Represent them as two windows on adjacent
    weekdays so overlap and boundary rules remain explicit.
    """

    weekday: int
    start: time
    end: time

    def __post_init__(self) -> None:
        if isinstance(self.weekday, bool) or not isinstance(self.weekday, int) or not 0 <= self.weekday <= 6:
            raise ValueError("weekday must be an integer from 0 (Monday) to 6 (Sunday)")
        if not isinstance(self.start, time) or not isinstance(self.end, time):
            raise ValueError("start and end must be time values")
        if self.start.tzinfo is not None or self.end.tzinfo is not None:
            raise ValueError("availability times must be local wall-clock times without timezone offsets")
        if self.start >= self.end:
            raise ValueError("availability window must end after it starts on the same weekday")


def validate_weekly_availability(windows: list[AvailabilityWindow]) -> tuple[AvailabilityWindow, ...]:
    """Return sorted immutable windows; reject overlapping windows per weekday."""
    if not isinstance(windows, list):
        raise ValueError("windows must be a list")
    if any(not isinstance(window, AvailabilityWindow) for window in windows):
        raise ValueError("every window must be an AvailabilityWindow")

    ordered = sorted(windows, key=lambda w: (w.weekday, w.start, w.end))
    previous: AvailabilityWindow | None = None
    for current in ordered:
        if previous is not None and current.weekday == previous.weekday and current.start < previous.end:
            raise ValueError("availability windows must not overlap on the same weekday")
        previous = current
    return tuple(ordered)
