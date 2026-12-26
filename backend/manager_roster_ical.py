"""Offline manager-only iCalendar export of scheduled shifts; no external delivery."""
from datetime import datetime, timezone
from manager_roster_snapshot import manager_roster_snapshot

def _text(value):
    if not isinstance(value, str) or not value or len(value) > 128 or any(ord(c) < 32 for c in value):
        raise ValueError("invalid calendar field")
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")

def export_manager_roster_ical(*, principal, db, week_start):
    roster = manager_roster_snapshot(principal=principal, db=db, week_start=week_start)
    if roster["status"] == "missing":
        raise ValueError("missing roster cannot be exported")
    if roster["status"] not in ("draft", "published"):
        raise ValueError("invalid roster status")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//HORECA//Offline Synthetic Roster//EN", "CALSCALE:GREGORIAN", "X-WR-CALNAME:HORECA Scheduled Shifts"]
    seen = set()
    for shift in roster["shifts"]:
        if shift.get("venue_id") != roster["venue_id"]:
            raise ValueError("cross-venue shift")
        identifier = _text(shift.get("shift_id"))
        if identifier in seen:
            raise ValueError("duplicate shift ID")
        seen.add(identifier)
        start = shift.get("starts_at", shift.get("start"))
        end = shift.get("ends_at", shift.get("end"))
        try:
            a, b = datetime.fromisoformat(start), datetime.fromisoformat(end)
        except (TypeError, ValueError):
            raise ValueError("invalid shift time") from None
        if any(t.tzinfo is None or t.utcoffset() is None for t in (a, b)) or b <= a:
            raise ValueError("invalid aware shift interval")
        stamp = lambda t: t.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        staff, station = _text(shift.get("staff_id")), _text(shift.get("station_id"))
        lines += ["BEGIN:VEVENT", "UID:" + _text(roster["venue_id"]) + "-" + identifier + "-r" + str(roster["revision"]) + "@horeca.invalid",
                  "DTSTART:" + stamp(a), "DTEND:" + stamp(b),
                  "SUMMARY:Scheduled shift - " + station, "DESCRIPTION:Staff ID " + staff + " (schedule only; not attendance)",
                  "STATUS:TENTATIVE" if roster["status"] == "draft" else "STATUS:CONFIRMED", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    result = "\r\n".join(lines) + "\r\n"
    if len(result.encode("utf-8")) > 1_000_000:
        raise ValueError("calendar export too large")
    return result
