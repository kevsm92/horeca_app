"""Append-only, venue-scoped break event rules (kiosk/manager supplied timestamps only).

This is a pure domain layer: callers must authenticate the actor, resolve the
venue server-side, persist events transactionally, and enforce capability grants.
It does not determine legal break entitlement or automatically judge compliance.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass(frozen=True)
class BreakEvent:
    event_id: str
    venue_id: str
    staff_id: str
    actor_id: str
    kind: str  # START or END
    occurred_at: datetime


def _valid_identity(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _aware(value: datetime) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("occurred_at must be timezone-aware")


def _open_breaks(events: Iterable[BreakEvent], venue_id: str, staff_id: str) -> dict[str, BreakEvent]:
    opened: dict[str, BreakEvent] = {}
    seen_ids: set[str] = set()
    last_event_at: datetime | None = None
    for event in events:
        if not isinstance(event, BreakEvent):
            raise ValueError("events must contain BreakEvent values")
        _valid_identity(event.event_id, "event_id")
        _valid_identity(event.venue_id, "venue_id")
        _valid_identity(event.staff_id, "staff_id")
        _valid_identity(event.actor_id, "actor_id")
        _aware(event.occurred_at)
        if event.kind not in ("START", "END"):
            raise ValueError("kind must be START or END")
        if event.event_id in seen_ids:
            raise ValueError("duplicate event_id")
        seen_ids.add(event.event_id)
        if event.venue_id != venue_id or event.staff_id != staff_id:
            continue
        if last_event_at is not None and event.occurred_at < last_event_at:
            raise ValueError("break event history must be chronological")
        last_event_at = event.occurred_at
        if event.kind == "START":
            if event.event_id in opened:
                raise ValueError("duplicate break start")
            opened[event.event_id] = event
        else:
            # END references its START through event_id + ':end' convention.
            start_id = event.event_id.removesuffix(":end")
            start = opened.get(start_id)
            if start is None:
                raise ValueError("break end has no matching open start")
            if event.occurred_at <= start.occurred_at:
                raise ValueError("break end must follow break start")
            del opened[start_id]
    return opened


def start_break_event(*, events: Iterable[BreakEvent], event_id: str,
                      venue_id: str, staff_id: str, actor_id: str,
                      occurred_at: datetime, server_venue_id: str) -> BreakEvent:
    """Create one start event; caller appends it atomically to the event ledger."""
    for value, field in ((event_id, "event_id"), (venue_id, "venue_id"),
                         (staff_id, "staff_id"), (actor_id, "actor_id"),
                         (server_venue_id, "server_venue_id")):
        _valid_identity(value, field)
    _aware(occurred_at)
    if venue_id != server_venue_id:
        raise PermissionError("break event venue does not match server venue")
    history = tuple(events)
    if any(e.event_id == event_id for e in history):
        raise ValueError("duplicate event_id")
    if _open_breaks(history, server_venue_id, staff_id):
        raise ValueError("staff member already has an open break")
    matching = [e for e in history if e.venue_id == server_venue_id and e.staff_id == staff_id]
    if matching and occurred_at < matching[-1].occurred_at:
        raise ValueError("break event history must be chronological")
    return BreakEvent(event_id, server_venue_id, staff_id, actor_id, "START", occurred_at)


def end_break_event(*, events: Iterable[BreakEvent], start_event_id: str,
                    event_id: str, venue_id: str, staff_id: str, actor_id: str,
                    occurred_at: datetime, server_venue_id: str) -> BreakEvent:
    """Create a distinct END event without rewriting the original START."""
    for value, field in ((start_event_id, "start_event_id"), (event_id, "event_id"),
                         (venue_id, "venue_id"), (staff_id, "staff_id"),
                         (actor_id, "actor_id"), (server_venue_id, "server_venue_id")):
        _valid_identity(value, field)
    _aware(occurred_at)
    if venue_id != server_venue_id:
        raise PermissionError("break event venue does not match server venue")
    if event_id != f"{start_event_id}:end":
        raise ValueError("event_id must equal start_event_id + ':end'")
    history = tuple(events)
    if any(e.event_id == event_id for e in history):
        raise ValueError("duplicate event_id")
    opened = _open_breaks(history, server_venue_id, staff_id)
    start = opened.get(start_event_id)
    if start is None:
        raise ValueError("break start is not open for this staff member and venue")
    if occurred_at <= start.occurred_at:
        raise ValueError("break end must follow break start")
    matching = [e for e in history if e.venue_id == server_venue_id and e.staff_id == staff_id]
    if matching and occurred_at < matching[-1].occurred_at:
        raise ValueError("break event history must be chronological")
    return BreakEvent(event_id, server_venue_id, staff_id, actor_id, "END", occurred_at)
