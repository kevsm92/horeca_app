"""Pure break-event state machine; callers own authenticated identity and persistence."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable


@dataclass(frozen=True)
class BreakEvent:
    event_id: str
    venue_id: str
    staff_id: str
    shift_id: str
    kind: str  # START or END
    occurred_at: datetime
    actor_id: str
    source: str = "kiosk"


@dataclass(frozen=True)
class BreakState:
    venue_id: str
    staff_id: str
    shift_id: str
    is_open: bool
    started_at: datetime | None
    ended_at: datetime | None
    total_completed: timedelta
    accepted_event_ids: tuple[str, ...]


def _aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")


def reduce_break_events(
    *, events: Iterable[BreakEvent], server_venue_id: str,
    staff_id: str, shift_id: str,
) -> BreakState:
    """Reduce ordered, venue-scoped kiosk/manager events; exact duplicate IDs are idempotent.

    Event order is append order. Corrections must be represented by a separate
    manager-reviewed audit workflow, not by rewriting or backdating these events.
    """
    if not all(isinstance(v, str) and v.strip() for v in (server_venue_id, staff_id, shift_id)):
        raise ValueError("server venue, staff and shift identifiers must be non-empty")
    opened_at = None
    ended_at = None
    total = timedelta(0)
    accepted: dict[str, BreakEvent] = {}
    for event in events:
        if not isinstance(event, BreakEvent):
            raise ValueError("events must contain BreakEvent values")
        if not all(isinstance(v, str) and v.strip() for v in (
            event.event_id, event.venue_id, event.staff_id, event.shift_id, event.actor_id
        )):
            raise ValueError("event identifiers must be non-empty")
        if event.kind not in {"START", "END"}:
            raise ValueError("break event kind must be START or END")
        if event.source not in {"kiosk", "manager"}:
            raise ValueError("break event source must be kiosk or manager")
        _aware(event.occurred_at, "occurred_at")
        if event.venue_id != server_venue_id:
            continue
        if event.staff_id != staff_id or event.shift_id != shift_id:
            continue
        prior = accepted.get(event.event_id)
        if prior is not None:
            if prior != event:
                raise ValueError("event_id was reused with different event data")
            continue
        if event.kind == "START":
            if opened_at is not None:
                raise ValueError("break START requires no currently open break")
            opened_at = event.occurred_at
            ended_at = None
        else:
            if opened_at is None:
                raise ValueError("break END requires an open break")
            if event.occurred_at <= opened_at:
                raise ValueError("break END must be later than START")
            total += event.occurred_at - opened_at
            ended_at = event.occurred_at
            opened_at = None
        accepted[event.event_id] = event
    return BreakState(
        venue_id=server_venue_id, staff_id=staff_id, shift_id=shift_id,
        is_open=opened_at is not None, started_at=opened_at, ended_at=ended_at,
        total_completed=total, accepted_event_ids=tuple(accepted),
    )
