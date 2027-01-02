"""Manager planning projection of employee-declared recurring availability.

Preferences are advisory inputs, not shifts, attendance, contractual guarantees,
or a determination of statutory working-time compliance. This module is a pure
domain projection; an authenticated route and trusted storage adapter are
separate release-gated work.
"""
from datetime import date, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

READ_CAPABILITY = "staff.availability.review"
MAX_ROWS = 500


def manager_recurring_availability(*, principal, preferences, week_start,
                                   venue_timezone="Europe/Brussels", limit=MAX_ROWS, offset=0):
    """Return active same-venue preferences applicable to a Monday-based week.

    Only employee ID and the time interval needed for roster planning are
    returned. Free-text labels and unrelated employee fields are deliberately
    omitted. The venue and authorization scope come from the trusted principal.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("manager authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner", "hr_manager"):
        raise PermissionError("manager role required")
    venue_id = getattr(principal, "venue_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if READ_CAPABILITY not in getattr(principal, "capabilities", frozenset()):
        raise PermissionError("availability planning capability required")
    if not isinstance(week_start, date) or isinstance(week_start, __import__("datetime").datetime):
        raise ValueError("week_start must be a calendar date")
    if week_start.weekday() != 0:
        raise ValueError("week_start must be a Monday")
    if type(limit) is not int or not 1 <= limit <= MAX_ROWS:
        raise ValueError("limit must be an integer from 1 to 500")
    if type(offset) is not int or not 0 <= offset <= 100000:
        raise ValueError("offset must be an integer from 0 to 100000")
    if not isinstance(venue_timezone, str) or not venue_timezone.strip():
        raise ValueError("venue IANA timezone required")
    try:
        ZoneInfo(venue_timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("unknown venue IANA timezone") from None

    dates = [date.fromordinal(week_start.toordinal() + offset) for offset in range(7)]
    applicable = []
    seen = set()
    for preference in preferences:
        if not isinstance(preference, dict):
            raise ValueError("preferences must contain objects")
        # Foreign venue rows are excluded before their contents are inspected.
        if preference.get("venue_id") != venue_id:
            continue
        preference_id = preference.get("preference_id")
        employee_id = preference.get("employee_id")
        if not all(isinstance(value, str) and value.strip()
                   for value in (preference_id, employee_id)):
            raise ValueError("preference and employee identifiers required")
        if preference_id in seen:
            raise ValueError("duplicate preference ID")
        seen.add(preference_id)
        if preference.get("status") != "active":
            continue
        if preference.get("timezone") != venue_timezone:
            raise ValueError("preference timezone differs from venue timezone")
        weekday = preference.get("weekday")
        if type(weekday) is not int or weekday not in range(7):
            raise ValueError("weekday must be an integer from 0 to 6")
        try:
            starts_on = date.fromisoformat(preference["starts_on"])
            ends_on = (date.fromisoformat(preference["ends_on"])
                       if preference.get("ends_on") else None)
            start = time.fromisoformat(preference["local_start"])
            end = time.fromisoformat(preference["local_end"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("invalid preference dates or local interval") from None
        if (start.tzinfo is not None or end.tzinfo is not None
                or end <= start or (ends_on is not None and ends_on < starts_on)):
            raise ValueError("invalid preference interval or effective dates")
        for day in dates:
            if (day.weekday() == weekday and day >= starts_on
                    and (ends_on is None or day <= ends_on)):
                applicable.append({
                    "preference_id": preference_id,
                    "employee_id": employee_id,
                    "date": day.isoformat(),
                    "weekday": weekday,
                    "local_start": start.isoformat(timespec="minutes"),
                    "local_end": end.isoformat(timespec="minutes"),
                    "timezone": venue_timezone,
                })
    applicable.sort(key=lambda row: (
        row["date"], row["local_start"], row["employee_id"], row["preference_id"]
    ))
    page = applicable[offset:offset + limit]
    has_more = offset + len(page) < len(applicable)
    return {
        "week_start": week_start.isoformat(),
        "timezone": venue_timezone,
        "preferences": page,
        "count": len(page),
        "total_count": len(applicable),
        "has_more": has_more,
        "next_offset": offset + len(page) if has_more else None,
        "data_scope": "same_venue_active_recurring_availability_for_roster_planning",
        "semantics": "employee_declared_preference_not_shift_or_attendance",
    }
