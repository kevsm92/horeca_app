"""Derive factual break intervals from ordered attendance events.

This is a read-model helper, not a payroll or legal-compliance calculator.
Callers must authorize venue/staff scope before supplying events.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

@dataclass(frozen=True)
class BreakInterval:
    employee_id: str
    started_at: datetime
    ended_at: datetime | None

    @property
    def duration_seconds(self) -> int | None:
        if self.ended_at is None:
            return None
        return int((self.ended_at - self.started_at).total_seconds())


def project_break_intervals(events: Iterable[object]) -> tuple[BreakInterval, ...]:
    """Pair BREAK_START/END events per employee; preserve an open interval.

    Input order is authoritative and must be strictly chronological per employee.
    The caller should pass the already venue-filtered event stream. Unknown event
    kinds fail closed so malformed or future event types cannot disappear silently.
    """
    active: dict[str, datetime] = {}
    last: dict[str, datetime] = {}
    result: list[BreakInterval] = []
    for event in events:
        employee = getattr(event, "employee_id", None)
        kind = getattr(event, "kind", None)
        at = getattr(event, "occurred_at", None)
        if not isinstance(employee, str) or not employee:
            raise ValueError("employee_id required")
        if not isinstance(at, datetime) or at.tzinfo is None or at.utcoffset() is None:
            raise ValueError("break event timestamp must be timezone-aware")
        if employee in last and at <= last[employee]:
            raise ValueError("employee events must be strictly chronological")
        if kind not in {"BREAK_START", "BREAK_END"}:
            raise ValueError("unsupported break event kind")
        last[employee] = at
        if kind == "BREAK_START":
            if employee in active:
                raise ValueError("break already active")
            active[employee] = at
        else:
            start = active.pop(employee, None)
            if start is None:
                raise ValueError("break end without start")
            result.append(BreakInterval(employee, start, at))
    result.extend(BreakInterval(employee, start, None) for employee, start in active.items())
    return tuple(sorted(result, key=lambda item: (item.started_at, item.employee_id)))
