"""Append-only, venue-scoped staff break events (domain layer only)."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Literal

BreakAction = Literal["start", "end"]

@dataclass(frozen=True)
class BreakEvent:
    event_id: str
    venue_id: str
    staff_id: str
    shift_id: str
    action: BreakAction
    occurred_at: datetime
    recorded_at: datetime
    source: str = "kiosk"

@dataclass(frozen=True)
class BreakState:
    on_break: bool
    break_started_at: datetime | None
    completed_breaks: int


def _aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")


def calculate_break_state(*, events: Iterable[BreakEvent], server_venue_id: str,
                           staff_id: str, shift_id: str, as_of: datetime) -> BreakState:
    """Reduce trusted event records for one server-selected venue/staff/shift.

    Duplicate event IDs with identical payloads are idempotent. Conflicting reuse,
    invalid transitions and future/naive timestamps fail closed. No event is edited.
    """
    for value, name in ((server_venue_id, "server_venue_id"), (staff_id, "staff_id"), (shift_id, "shift_id")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    _aware(as_of, "as_of")
    selected: dict[str, BreakEvent] = {}
    for event in events:
        if not isinstance(event, BreakEvent):
            raise ValueError("events must contain BreakEvent values")
        if event.venue_id != server_venue_id or event.staff_id != staff_id or event.shift_id != shift_id:
            continue
        if not isinstance(event.event_id, str) or not event.event_id.strip():
            raise ValueError("event_id must be non-empty")
        if event.action not in ("start", "end"):
            raise ValueError("action must be start or end")
        _aware(event.occurred_at, "occurred_at")
        _aware(event.recorded_at, "recorded_at")
        if event.occurred_at > as_of or event.recorded_at > as_of:
            raise ValueError("break event cannot be in the future")
        previous = selected.get(event.event_id)
        if previous is not None and previous != event:
            raise ValueError("conflicting duplicate event_id")
        selected[event.event_id] = event
    ordered = sorted(selected.values(), key=lambda e: (e.occurred_at, e.recorded_at, e.event_id))
    active: datetime | None = None
    completed = 0
    for event in ordered:
        if event.action == "start":
            if active is not None:
                raise ValueError("break already active")
            active = event.occurred_at
        else:
            if active is None:
                raise ValueError("break end without active break")
            if event.occurred_at <= active:
                raise ValueError("break end must follow break start")
            active = None
            completed += 1
    return BreakState(active is not None, active, completed)
