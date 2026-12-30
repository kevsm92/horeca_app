"""Planning-only staffing target assessment using break-adjusted availability."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .station_availability import StationAvailability


@dataclass(frozen=True)
class StationAvailabilityAssessment:
    station_id: str
    required_staff: int
    scheduled_staff: int
    clocked_in_staff: int
    on_break_staff: int | None
    available_staff: int | None
    scheduled_gap: int
    available_gap: int | None
    status: str


def assess_station_availability_targets(
    *,
    availability: Sequence[StationAvailability] | None,
    required_staff_by_station: Mapping[str, int],
) -> tuple[StationAvailabilityAssessment, ...] | None:
    """Compare station targets with staff actually available to work.

    None means the entire projection is unavailable. A row with
    available_staff=None means break history is incomplete for that station;
    its availability gap and status remain unknown, never zero.
    Targets are venue-configured planning inputs, not legal staffing minima.
    """
    if availability is not None and not isinstance(availability, (tuple, list)):
        raise ValueError("availability must be a sequence or None")
    if not isinstance(required_staff_by_station, Mapping):
        raise ValueError("required_staff_by_station must be a mapping")

    targets: dict[str, int] = {}
    for station_id, target in required_staff_by_station.items():
        if not isinstance(station_id, str) or not station_id.strip():
            raise ValueError("station identifiers must be non-empty strings")
        if not isinstance(target, int) or isinstance(target, bool) or target < 0:
            raise ValueError("staffing targets must be non-negative integers")
        targets[station_id] = target

    if availability is None:
        return None

    observed: dict[str, StationAvailability] = {}
    for row in availability:
        if not isinstance(row, StationAvailability):
            raise ValueError("availability must contain StationAvailability values")
        if not isinstance(row.station_id, str) or not row.station_id.strip():
            raise ValueError("availability station identifiers must be non-empty")
        if row.station_id in observed:
            raise ValueError("availability must contain at most one row per station")
        counts = (row.scheduled_staff, row.clocked_in_staff)
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in counts):
            raise ValueError("staff counts must be non-negative integers")
        if row.clocked_in_staff > row.scheduled_staff:
            raise ValueError("clocked-in staff cannot exceed scheduled staff")
        if not isinstance(row.break_state_available, bool):
            raise ValueError("break_state_available must be boolean")
        if row.break_state_available:
            if row.available_staff is None or row.on_break_staff is None:
                raise ValueError("complete break source requires known availability counts")
        elif row.clocked_in_staff == 0:
            if row.available_staff != 0 or row.on_break_staff != 0:
                raise ValueError("zero clocked-in staff must reconcile to zero availability")
        elif row.available_staff is not None or row.on_break_staff is not None:
            raise ValueError("incomplete break source requires unknown availability counts")

        if row.available_staff is not None:
            if not isinstance(row.available_staff, int) or isinstance(row.available_staff, bool) or row.available_staff < 0:
                raise ValueError("available staff must be a non-negative integer")
            if not isinstance(row.on_break_staff, int) or isinstance(row.on_break_staff, bool) or row.on_break_staff < 0:
                raise ValueError("known break count must be a non-negative integer")
            if row.on_break_staff + row.available_staff != row.clocked_in_staff:
                raise ValueError("available and on-break staff must reconcile to clocked-in staff")
        observed[row.station_id] = row

    result: list[StationAvailabilityAssessment] = []
    for station_id in sorted(set(targets) | set(observed)):
        target = targets.get(station_id, 0)
        row = observed.get(station_id)
        scheduled = row.scheduled_staff if row else 0
        clocked = row.clocked_in_staff if row else 0
        on_break = row.on_break_staff if row else 0
        available = row.available_staff if row else 0
        gap = None if available is None else max(0, target - available)
        status = "unknown" if gap is None else ("below_target" if gap else "at_or_above_target")
        result.append(StationAvailabilityAssessment(
            station_id=station_id,
            required_staff=target,
            scheduled_staff=scheduled,
            clocked_in_staff=clocked,
            on_break_staff=on_break,
            available_staff=available,
            scheduled_gap=max(0, target - scheduled),
            available_gap=gap,
            status=status,
        ))
    return tuple(result)
