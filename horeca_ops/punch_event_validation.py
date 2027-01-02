"""Pure kiosk punch validation for synthetic workforce workflows.

This policy validates one event against an existing event stream. Persistence,
device authentication, venue resolution and audit append remain service-layer duties.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable


@dataclass(frozen=True)
class Punch:
    event_id: str
    venue_id: str
    staff_id: str
    shift_id: str
    kind: str
    occurred_at: datetime
    device_id: str


@dataclass(frozen=True)
class PunchDecision:
    accepted: bool
    duplicate: bool
    reason: str


def validate_kiosk_punch(candidate: Punch, existing: Iterable[Punch], *,
                         expected_venue_id: str, registered_device_ids: set[str],
                         now: datetime, allowed_clock_skew_seconds: int = 120) -> PunchDecision:
    """Fail closed on identity/scope/time errors; exact event replay is idempotent."""
    required = (candidate.event_id, candidate.venue_id, candidate.staff_id,
                candidate.shift_id, candidate.device_id, expected_venue_id)
    if any(not isinstance(value, str) or not value.strip() for value in required):
        raise ValueError("punch identifiers are required")
    if candidate.kind not in {"in", "out"}:
        raise ValueError("punch kind must be in or out")
    for value in (candidate.occurred_at, now):
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("punch timestamps must be timezone-aware")
    if not isinstance(allowed_clock_skew_seconds, int) or isinstance(allowed_clock_skew_seconds, bool) or not 0 <= allowed_clock_skew_seconds <= 600:
        raise ValueError("clock skew allowance is outside policy")
    if candidate.venue_id != expected_venue_id:
        return PunchDecision(False, False, "venue_mismatch")
    if candidate.device_id not in registered_device_ids:
        return PunchDecision(False, False, "unregistered_kiosk")
    delta = (candidate.occurred_at.astimezone(timezone.utc) -
             now.astimezone(timezone.utc)).total_seconds()
    if delta > allowed_clock_skew_seconds:
        return PunchDecision(False, False, "timestamp_in_future")
    events = list(existing)
    for event in events:
        if event.event_id == candidate.event_id:
            if event == candidate:
                return PunchDecision(True, True, "idempotent_replay")
            return PunchDecision(False, False, "event_id_collision")
    relevant = [event for event in events
                if (event.venue_id == candidate.venue_id
                    and event.staff_id == candidate.staff_id
                    and event.shift_id == candidate.shift_id)]
    if any(event.occurred_at.tzinfo is None or event.occurred_at.utcoffset() is None
           for event in relevant):
        raise ValueError("existing punch timestamps must be timezone-aware")
    relevant.sort(key=lambda event: (event.occurred_at.astimezone(timezone.utc), event.event_id))
    instant = candidate.occurred_at.astimezone(timezone.utc)
    if any(event.occurred_at.astimezone(timezone.utc) == instant for event in relevant):
        return PunchDecision(False, False, "same_instant_conflict")
    if relevant and instant < relevant[-1].occurred_at.astimezone(timezone.utc):
        return PunchDecision(False, False, "out_of_order_event")
    expected = "out" if relevant and relevant[-1].kind == "in" else "in"
    if any(event.kind not in {"in", "out"} for event in relevant):
        raise ValueError("existing punch kind is invalid")
    if candidate.kind != expected:
        return PunchDecision(False, False, "invalid_transition")
    return PunchDecision(True, False, "accepted")
