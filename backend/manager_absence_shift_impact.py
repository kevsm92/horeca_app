"""Manager-only projection linking venue absences to affected scheduled shifts."""
from datetime import date

_ACTIVE = frozenset({"reported", "pending_review", "approved"})


def manager_absence_shift_impact(*, principal, absences, shifts,
                                 start_date, end_date, limit=250):
    """Return minimal scheduled-shift impact; never infer actual attendance."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue_id = getattr(principal, "venue_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue scope required")
    try:
        start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    except (TypeError, ValueError) as exc:
        raise ValueError("coverage dates must be ISO-8601 calendar dates") from exc
    if (start.isoformat() != start_date or end.isoformat() != end_date
            or start > end or (end - start).days > 30):
        raise ValueError("coverage date interval is invalid")
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("limit must be an integer between 1 and 500")

    absence_by_staff = {}
    for item in absences:
        if item.get("venue_id") != venue_id or item.get("status") not in _ACTIVE:
            continue
        try:
            a, b = date.fromisoformat(item["start_date"]), date.fromisoformat(item["end_date"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("absence dates must be ISO-8601 calendar dates") from exc
        if a.isoformat() != item["start_date"] or b.isoformat() != item["end_date"] or a > b:
            raise ValueError("absence date interval is invalid")
        staff_id, absence_id = item.get("staff_id"), item.get("absence_id")
        if (not isinstance(staff_id, str) or not staff_id.strip()
                or not isinstance(absence_id, str) or not absence_id.strip()):
            raise ValueError("absence identity is required")
        absence_by_staff.setdefault(staff_id, []).append((a, b, absence_id, item["status"]))

    impacted = []
    for shift in shifts:
        if shift.get("venue_id") != venue_id:
            continue
        try:
            day = date.fromisoformat(shift["shift_date"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("shift date must be an ISO-8601 calendar date") from exc
        if day.isoformat() != shift["shift_date"]:
            raise ValueError("shift date must be canonical ISO-8601")
        if not start <= day <= end:
            continue
        staff_id, shift_id = shift.get("staff_id"), shift.get("shift_id")
        if (not isinstance(staff_id, str) or not staff_id.strip()
                or not isinstance(shift_id, str) or not shift_id.strip()):
            raise ValueError("shift identity is required")
        matches = [(absence_id, status)
                   for a, b, absence_id, status in absence_by_staff.get(staff_id, ())
                   if a <= day <= b]
        for absence_id, status in matches:
            impacted.append({
                "shift_id": shift_id, "staff_id": staff_id,
                "shift_date": day.isoformat(), "absence_id": absence_id,
                "absence_status": status, "attendance_status": "not_inferred",
            })
    impacted.sort(key=lambda row: (row["shift_date"], row["staff_id"],
                                   row["shift_id"], row["absence_id"]))
    return {
        "impacted_shifts": impacted[:limit],
        "window": {"start_date": start.isoformat(), "end_date": end.isoformat()},
        "data_scope": "manager_venue_absence_shift_impact_minimal",
    }
