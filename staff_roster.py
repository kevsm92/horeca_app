"""Venue-scoped weekly roster projection; synthetic data only."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone


@dataclass(frozen=True)
class Shift:
    id: str
    staff_id: str
    venue_id: str
    role: str
    station: str
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class StaffMember:
    id: str
    venue_id: str
    display_name: str


@dataclass(frozen=True)
class RosterEntry:
    staff_id: str
    display_name: str
    role: str
    station: str
    shift_id: str | None
    starts_at: datetime | None
    ends_at: datetime | None


def week_start(monday: date) -> date:
    if monday.weekday() != 0:
        raise ValueError("week must start on Monday")
    return monday


def weekly_roster(
    *, venue_id: str, week: date, staff: list[StaffMember], shifts: list[Shift]
) -> list[tuple[date, list[RosterEntry]]]:
    """Project a Monday-Sunday roster without inferring attendance."""
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id required")
    week_start(week)

    if any(member.venue_id != venue_id for member in staff):
        raise PermissionError("cross-venue roster input")
    if any(shift.venue_id != venue_id for shift in shifts):
        raise PermissionError("cross-venue roster input")

    staff_by_id = {member.id: member for member in staff}
    if len(staff_by_id) != len(staff):
        raise ValueError("duplicate staff id")

    for shift in shifts:
        if shift.staff_id not in staff_by_id:
            raise ValueError("shift references unknown staff")
        if (
            shift.starts_at.tzinfo is None
            or shift.ends_at.tzinfo is None
            or shift.ends_at <= shift.starts_at
        ):
            raise ValueError("shift times must be timezone-aware and ordered")

    days: list[tuple[date, list[RosterEntry]]] = []
    for offset in range(7):
        day = week + timedelta(days=offset)
        rows: list[RosterEntry] = []
        for member in staff:
            matches = [
                shift
                for shift in shifts
                if shift.staff_id == member.id
                and shift.starts_at.astimezone(timezone.utc).date() <= day
                and shift.ends_at.astimezone(timezone.utc).date() >= day
            ]
            matches.sort(key=lambda shift: shift.starts_at)

            if not matches:
                rows.append(
                    RosterEntry(
                        member.id,
                        member.display_name,
                        "",
                        "",
                        None,
                        None,
                        None,
                    )
                )
                continue

            for shift in matches:
                rows.append(
                    RosterEntry(
                        member.id,
                        member.display_name,
                        shift.role,
                        shift.station,
                        shift.id,
                        shift.starts_at,
                        shift.ends_at,
                    )
                )
        days.append((day, rows))

    return days
