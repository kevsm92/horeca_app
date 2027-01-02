"""Compose manager roster-planning preferences with approved dated exceptions.

Pure offline projection. It never mutates shifts or infers attendance. Partial-day
exceptions are surfaced for DST-aware review rather than guessed or silently applied.
"""
from datetime import date

from horeca_ops.dated_availability import (
    AvailabilityKind, DatedAvailabilityException, ExceptionStatus,
)

READ_CAPABILITY = "staff.availability.review"


def compose_manager_roster_availability(*, principal, week_start: date,
                                        recurring_preferences, exceptions,
                                        venue_timezone="Europe/Brussels"):
    if (not getattr(principal, "authenticated", False)
            or getattr(principal, "role", None) not in ("manager", "owner", "hr_manager")
            or not isinstance(getattr(principal, "venue_id", None), str)
            or not principal.venue_id.strip()
            or READ_CAPABILITY not in getattr(principal, "capabilities", frozenset())):
        raise PermissionError("manager availability review capability required")
    if type(week_start) is not date or week_start.weekday() != 0:
        raise ValueError("Monday week start required")
    if not isinstance(venue_timezone, str) or not venue_timezone.strip():
        raise ValueError("venue timezone required")
    if not isinstance(recurring_preferences, list) or not isinstance(exceptions, list):
        raise ValueError("availability inputs must be lists")

    end = date.fromordinal(week_start.toordinal() + 7)
    recurring = []
    for row in recurring_preferences:
        if not isinstance(row, dict):
            raise ValueError("recurring preference row required")
        try:
            occurrence = date.fromisoformat(row.get("date", ""))
        except (TypeError, ValueError):
            raise ValueError("recurring preference date must be ISO calendar date") from None
        if not (week_start <= occurrence < end):
            raise ValueError("recurring preference outside selected week")
        if (not isinstance(row.get("preference_id"), str) or not row["preference_id"].strip()
                or not isinstance(row.get("employee_id"), str) or not row["employee_id"].strip()):
            raise ValueError("preference and employee identifiers required")
        if row.get("timezone") != venue_timezone:
            raise ValueError("recurring preference timezone mismatch")
        recurring.append(dict(row))

    overlays = {}
    for item in exceptions:
        if not isinstance(item, DatedAvailabilityException):
            raise ValueError("typed dated availability exception required")
        # Exclude foreign-venue records before inspecting their other fields.
        if item.venue_id != principal.venue_id or item.status is not ExceptionStatus.APPROVED:
            continue
        if item.venue_timezone != venue_timezone:
            raise ValueError("exception timezone differs from venue timezone")
        first = max(item.start_date, week_start)
        last = min(item.end_date, date.fromordinal(end.toordinal() - 1))
        if first > last:
            continue
        day = first
        while day <= last:
            key = (item.staff_id, day.isoformat())
            overlays.setdefault(key, []).append(item)
            day = date.fromordinal(day.toordinal() + 1)

    exception_rows = []
    for (staff_id, day), items in sorted(overlays.items()):
        if len(items) > 1:
            exception_rows.append({"staff_id": staff_id, "date": day,
                "status": "conflict_review_required",
                "exception_ids": sorted(item.request_id for item in items),
                "source": "approved_dated_exceptions"})
            continue
        item = items[0]
        if item.local_start is not None:
            status = "partial_day_dst_resolution_required"
        else:
            status = item.availability_kind.value.lower()
        exception_rows.append({"staff_id": staff_id, "date": day,
            "status": status, "exception_ids": [item.request_id],
            "source": "approved_dated_exceptions"})

    recurring.sort(key=lambda row: (row["date"], row.get("local_start", ""),
                                    row.get("employee_id", ""), row.get("preference_id", "")))
    return {"week_start": week_start.isoformat(), "timezone": venue_timezone,
            "recurring_preferences": recurring, "approved_exceptions": exception_rows,
            "source": "venue_scoped_availability_planning", "actual_presence": "unknown",
            "shifts_created": False, "manager_review_required": any(
                row["status"] in ("conflict_review_required", "partial_day_dst_resolution_required")
                for row in exception_rows)}
