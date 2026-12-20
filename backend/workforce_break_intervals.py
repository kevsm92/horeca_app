"""Derive factual break intervals from ordered attendance events.

This is a read-model helper, not a payroll or legal-compliance calculator.
Callers must authorize venue/staff scope and resolve shift_id from the
authoritative attendance ledger before supplying events.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable


@dataclass(frozen=True)
class BreakInterval:
    employee_id: str
    shift_id: str
    started_at: datetime
    ended_at: datetime | None

    @property
    def duration_seconds(self) -> int | None:
        if self.ended_at is None:
            return None
        return int((self.ended_at - self.started_at).total_seconds())


def project_break_intervals(events: Iterable[object]) -> tuple[BreakInterval, ...]:
    """Pair break events per employee/shift; preserve unresolved open intervals.

    Input order must be strictly chronological by instant within each
    employee/shift stream. The caller supplies an already authorized and
    venue-filtered stream. A shift identifier is mandatory and is never
    inferred. Returned timestamps are normalized UTC instants.
    """
    active: dict[tuple[str, str], datetime] = {}
    last: dict[tuple[str, str], datetime] = {}
    result: list[BreakInterval] = []
    for event in events:
        employee = getattr(event, "employee_id", None)
        shift = getattr(event, "shift_id", None)
        kind = getattr(event, "kind", None)
        at = getattr(event, "occurred_at", None)
        if not isinstance(employee, str) or not employee.strip():
            raise ValueError("employee_id required")
        if not isinstance(shift, str) or not shift.strip():
            raise ValueError("shift_id required")
        if not isinstance(at, datetime) or at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("break event timestamp must be timezone-aware")
        instant = at.astimezone(timezone.utc)
        key = (employee, shift)
        if key in last and instant <= last[key]:
            raise ValueError("employee/shift events must be strictly chronological")
        if kind not in {"BREAK_START", "BREAK_END"}:
            raise ValueError("unsupported break event kind")
        last[key] = instant
        if kind == "BREAK_START":
            if key in active:
                raise ValueError("break already active")
            active[key] = instant
        else:
            start = active.pop(key, None)
            if start is None:
                raise ValueError("break end without start for employee/shift")
            result.append(BreakInterval(employee, shift, start, instant))
    result.extend(
        BreakInterval(employee, shift, start, None)
        for (employee, shift), start in active.items()
    )
    return tuple(sorted(
        result,
        key=lambda item: (item.started_at, item.employee_id, item.shift_id),
    ))
