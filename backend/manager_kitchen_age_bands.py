"""Offline manager KPI: unresolved kitchen ticket age, not employee scoring."""
from datetime import datetime, timezone


def kitchen_age_bands(*, principal, tickets, as_of, warning_minutes):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authentication required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("aware as_of required")
    if type(warning_minutes) is not int or not 1 <= warning_minutes <= 1440:
        raise ValueError("venue-configured warning minutes must be 1..1440")
    now = as_of.astimezone(timezone.utc)
    if tickets is None:
        metrics = {"within_warning": None, "at_or_over_warning": None, "oldest_open_minutes": None}
        status = "unavailable"
    else:
        seen, ages = set(), []
        for ticket in tickets:
            if ticket["venue_id"] != venue:
                continue
            ident, state, created = (ticket.get(k) for k in ("id", "status", "created_at"))
            if not isinstance(ident, str) or not ident or ident in seen:
                raise ValueError("invalid or duplicate ticket ID")
            seen.add(ident)
            if state not in ("queued", "preparing", "ready", "handed_off", "voided"):
                raise ValueError("unknown ticket state")
            if not isinstance(created, datetime) or created.tzinfo is None or created.utcoffset() is None:
                raise ValueError("aware ticket timestamp required")
            seconds = (now - created.astimezone(timezone.utc)).total_seconds()
            if seconds < 0:
                raise ValueError("future ticket timestamp")
            if state in ("queued", "preparing", "ready"):
                ages.append(int(seconds // 60))
        metrics = {"within_warning": sum(a < warning_minutes for a in ages),
                   "at_or_over_warning": sum(a >= warning_minutes for a in ages),
                   "oldest_open_minutes": max(ages, default=None)}
        status = "available"
    return {"venue_id": venue, "as_of_utc": now.isoformat(),
            "source": "trusted_ticket_records" if tickets is not None else "not_connected",
            "status": status, "warning_minutes": warning_minutes, "metrics": metrics, "is_live": False}
