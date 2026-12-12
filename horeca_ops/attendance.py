"""Venue-scoped attendance event projection primitives.

This module deliberately does not expose an HTTP endpoint or accept a client
venue selector. Callers must resolve venue scope and authorize access before
passing events here. Event timestamps are server-generated and timezone-aware.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Literal

PunchKind = Literal["CLOCK_IN", "BREAK_START", "BREAK_END", "CLOCK_OUT"]


@dataclass(frozen=True)
class AttendanceEvent:
    event_id: str
    venue_id: str
    employee_id: str
    kind: PunchKind
    occurred_at: datetime


@dataclass(frozen=True)
class AttendanceState:
    employee_id: str
    status: Literal["CLOCKED_OUT", "WORKING", "ON_BREAK"]
    last_event_at: datetime | None


_NEXT: dict[str, dict[str, str]] = {
    "CLOCKED_OUT": {"CLOCK_IN": "WORKING"},
    "WORKING": {"BREAK_START": "ON_BREAK", "CLOCK_OUT": "CLOCKED_OUT"},
    "ON_BREAK": {"BREAK_END": "WORKING"},
}


def project_attendance(
    *, venue_id: str, events: Iterable[AttendanceEvent]
) -> dict[str, AttendanceState]:
    """Project a venue's append-only punch events; duplicate IDs fail closed.

    Events must be server-timestamped, timezone-aware and strictly ordered per
    employee. Invalid transitions are rejected rather than silently repaired.
    """
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id must be non-empty")

    seen: set[str] = set()
    states: dict[str, AttendanceState] = {}
    last_by_employee: dict[str, datetime] = {}

    for event in events:
        if event.venue_id != venue_id:
            raise ValueError("cross-venue event")
        if not event.event_id or event.event_id in seen:
            raise ValueError("duplicate or empty event_id")
        if not event.employee_id:
            raise ValueError("employee_id must be non-empty")
        if event.occurred_at.tzinfo is None or event.occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must be timezone-aware")
        previous_time = last_by_employee.get(event.employee_id)
        if previous_time is not None and event.occurred_at <= previous_time:
            raise ValueError("employee events must be strictly chronological")

        current = states.get(
            event.employee_id,
            AttendanceState(event.employee_id, "CLOCKED_OUT", None),
        )
        next_status = _NEXT[current.status].get(event.kind)
        if next_status is None:
            raise ValueError(f"invalid transition: {current.status} -> {event.kind}")

        seen.add(event.event_id)
        last_by_employee[event.employee_id] = event.occurred_at
        states[event.employee_id] = AttendanceState(
            event.employee_id, next_status, event.occurred_at
        )

    return states
