"""Manager 'working now' projection combining scheduled shifts with trusted attendance.

The caller must obtain the roster through manager_week_snapshot and attendance
states from the venue-scoped immutable-event projection after authorization.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Mapping, Any


def manager_presence_view(*, roster_snapshot: Mapping[str, Any],
                          attendance_by_staff: Mapping[str, Mapping[str, Any]] | None,
                          now: datetime) -> dict[str, Any]:
    """Annotate a manager's roster snapshot with actual, independently sourced state.

    Attendance records must carry venue_id, state, integrity_status and
    generated_at. Foreign-venue records fail closed. Missing attendance remains
    unknown; inconsistent projections are surfaced, never converted to present.
    """
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    if not isinstance(roster_snapshot, Mapping):
        raise ValueError("roster_snapshot is required")
    venue_id = roster_snapshot.get("venue_id")
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("roster venue is required")
    attendance = attendance_by_staff or {}
    if not isinstance(attendance, Mapping):
        raise ValueError("attendance_by_staff must be a mapping")
    now_utc = now.astimezone(timezone.utc)
    people = []
    for person in roster_snapshot.get("staff", []):
        staff_id = person.get("id")
        if not isinstance(staff_id, str) or not staff_id:
            raise ValueError("roster staff id is required")
        record = attendance.get(staff_id)
        if record is None:
            state, integrity, as_of = "unknown", "unavailable", None
        else:
            if record.get("venue_id") != venue_id:
                raise ValueError("cross-venue attendance record")
            state, integrity, as_of = (record.get("attendance_state"),
                                       record.get("integrity_status"),
                                       record.get("generated_at"))
            if state not in {"off", "working", "on_break"}:
                raise ValueError("invalid attendance state")
            if integrity not in {"consistent", "inconsistent"}:
                raise ValueError("invalid attendance integrity")
            if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
                raise ValueError("attendance generated_at must be timezone-aware")
            if as_of > now:
                raise ValueError("attendance snapshot cannot be from the future")
        active, upcoming = [], []
        for shift in person.get("shifts", []):
            start = datetime.fromisoformat(shift["start"].replace("Z", "+00:00"))
            end = datetime.fromisoformat(shift["end"].replace("Z", "+00:00"))
            if start.tzinfo is None or end.tzinfo is None or end <= start:
                raise ValueError("shift bounds must be valid timezone-aware instants")
            start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
            if start <= now_utc < end:
                active.append(shift)
            elif start > now_utc:
                upcoming.append(shift)
        actual = state in {"working", "on_break"} and integrity == "consistent"
        people.append({
            "id": staff_id, "name": person.get("name"), "station": person.get("station"),
            "attendance_state": state, "attendance_integrity": integrity,
            "attendance_as_of": as_of, "is_actually_present": actual,
            "is_scheduled_now": bool(active),
            "active_shift_ids": [s["id"] for s in active],
            "next_shift_start": min((s["start"] for s in upcoming), default=None),
        })
    return {
        "venue_id": venue_id, "generated_at": now,
        "source": "roster_plus_attendance_projection", "staff": people,
        "actual_present_count": sum(p["is_actually_present"] for p in people),
        "scheduled_now_count": sum(p["is_scheduled_now"] for p in people),
    }
