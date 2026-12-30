"""Station-level availability distinct from scheduled and clocked-in presence."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from horeca_ops.break_events import BreakState
from horeca_ops.station_coverage import ShiftCoverageRecord


@dataclass(frozen=True)
class StationAvailability:
    station_id: str
    scheduled_staff: int
    clocked_in_staff: int
    on_break_staff: int | None
    available_staff: int | None
    break_state_available: bool


def _aware(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def aggregate_station_availability(
    *,
    records: Iterable[ShiftCoverageRecord],
    break_states: Iterable[BreakState] | None,
    server_venue_id: str,
    at: datetime,
) -> tuple[StationAvailability, ...]:
    """Aggregate unique staff per station without conflating presence and availability.

    None means the break source is unavailable. An empty iterable means a
    successfully replayed source with no break events.
    """
    instant = _aware(at, "at")
    if not isinstance(server_venue_id, str) or not server_venue_id.strip():
        raise ValueError("server_venue_id must be a non-empty string")

    source_available = break_states is not None
    states: dict[tuple[str, str, str], BreakState] = {}
    if source_available:
        for state in break_states:
            if not isinstance(state, BreakState):
                raise ValueError("break_states must contain BreakState values")
            key = (state.venue_id, state.staff_id, state.shift_id)
            prior = states.get(key)
            if prior is not None and prior != state:
                raise ValueError("conflicting break states for shift")
            states[key] = state

    scheduled: dict[str, set[str]] = {}
    clocked: dict[str, set[str]] = {}
    on_break: dict[str, set[str]] = {}
    for record in records:
        if not isinstance(record, ShiftCoverageRecord):
            raise ValueError("records must contain ShiftCoverageRecord values")
        if record.venue_id != server_venue_id:
            continue
        if not all(isinstance(v, str) and v.strip() for v in (
            record.staff_id, record.venue_id, record.station_id
        )):
            raise ValueError("staff, venue and station identifiers must be non-empty")
        start = _aware(record.starts_at, "starts_at")
        end = _aware(record.ends_at, "ends_at")
        if end <= start:
            raise ValueError("shift end must be after shift start")
        punch_in = _aware(record.clocked_in_at, "clocked_in_at") if record.clocked_in_at is not None else None
        punch_out = _aware(record.clocked_out_at, "clocked_out_at") if record.clocked_out_at is not None else None
        if punch_out is not None and punch_in is None:
            raise ValueError("clock-out requires a clock-in")
        if punch_in is not None and punch_in > instant:
            raise ValueError("clock-in cannot be in the future relative to aggregation")
        if punch_out is not None and punch_out < punch_in:
            raise ValueError("clock-out cannot precede clock-in")
        if not (start <= instant < end):
            continue
        scheduled.setdefault(record.station_id, set()).add(record.staff_id)
        if punch_in is None or punch_in > instant or (punch_out is not None and punch_out <= instant):
            continue
        clocked.setdefault(record.station_id, set()).add(record.staff_id)
        if source_available:
            if not isinstance(record.shift_id, str) or not record.shift_id.strip():
                raise ValueError("shift_id is required for complete break reconciliation")
            state = states.get((server_venue_id, record.staff_id, record.shift_id))
            if state is not None and state.is_open:
                on_break.setdefault(record.station_id, set()).add(record.staff_id)

    results = []
    for station in sorted(scheduled):
        scheduled_count = len(scheduled[station])
        clocked_count = len(clocked.get(station, set()))
        if source_available:
            on_break_count = len(on_break.get(station, set()))
            if on_break_count > clocked_count:
                raise ValueError("break state exceeds clocked-in station staff")
            available_count = clocked_count - on_break_count
        else:
            on_break_count = None if clocked_count else 0
            available_count = None if clocked_count else 0
        results.append(StationAvailability(
            station_id=station,
            scheduled_staff=scheduled_count,
            clocked_in_staff=clocked_count,
            on_break_staff=on_break_count,
            available_staff=available_count,
            break_state_available=source_available,
        ))
    return tuple(results)
