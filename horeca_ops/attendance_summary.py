"""Elapsed-time summary over immutable attendance events; not a payroll result."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from .attendance import AttendanceEvent, project_attendance


@dataclass(frozen=True)
class AttendanceSummary:
    employee_id: str
    worked_seconds: int
    break_seconds: int
    status: str
    last_event_at: datetime | None
    as_of: datetime
    session_open: bool


def _elapsed_seconds(start: datetime, end: datetime) -> int:
    # Normalize to UTC: subtraction within one ZoneInfo instance otherwise
    # follows wall time across DST transitions rather than actual elapsed time.
    return int((end.astimezone(timezone.utc) - start.astimezone(timezone.utc)).total_seconds())


def summarize_attendance(
    *, venue_id: str, employee_id: str, events: Iterable[AttendanceEvent], as_of: datetime
) -> AttendanceSummary:
    """Sum elapsed working/break intervals for one employee within one venue.

    An open interval is measured only up to the supplied server-side as_of;
    callers must not present this estimate as approved timesheet or pay data.
    """
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    if not isinstance(employee_id, str) or not employee_id.strip():
        raise ValueError("employee_id must be non-empty")

    selected = [event for event in events if event.employee_id == employee_id]
    states = project_attendance(venue_id=venue_id, events=selected)
    state = states.get(employee_id)
    if state is None:
        return AttendanceSummary(employee_id, 0, 0, "CLOCKED_OUT", None, as_of, False)
    if state.last_event_at is not None and as_of < state.last_event_at:
        raise ValueError("as_of must not precede the latest attendance event")

    worked = 0
    breaks = 0
    status = "CLOCKED_OUT"
    interval_start: datetime | None = None
    last_event_at: datetime | None = None
    for event in selected:
        last_event_at = event.occurred_at
        if event.kind == "CLOCK_IN":
            status, interval_start = "WORKING", event.occurred_at
        elif event.kind == "BREAK_START":
            if interval_start is None:
                raise ValueError("working interval missing start")
            worked += _elapsed_seconds(interval_start, event.occurred_at)
            status, interval_start = "ON_BREAK", event.occurred_at
        elif event.kind == "BREAK_END":
            if interval_start is None:
                raise ValueError("break interval missing start")
            breaks += _elapsed_seconds(interval_start, event.occurred_at)
            status, interval_start = "WORKING", event.occurred_at
        elif event.kind == "CLOCK_OUT":
            if interval_start is None:
                raise ValueError("working interval missing start")
            worked += _elapsed_seconds(interval_start, event.occurred_at)
            status, interval_start = "CLOCKED_OUT", None

    session_open = status != "CLOCKED_OUT"
    if session_open and interval_start is not None:
        elapsed = _elapsed_seconds(interval_start, as_of)
        if status == "WORKING":
            worked += elapsed
        else:
            breaks += elapsed
    return AttendanceSummary(employee_id, worked, breaks, status, last_event_at, as_of, session_open)
