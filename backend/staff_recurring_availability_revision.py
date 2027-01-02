"""Revision-checked updates and withdrawal for employee recurring preferences.

Pure domain transition: the caller persists the returned template and audit
event atomically, enforcing event/preference uniqueness in trusted storage.
"""
from datetime import datetime, timezone


def revise_weekly_preference(*, principal, current, expected_revision,
                             event_id, changes, recorded_at):
    """Apply employee-owned changes with optimistic concurrency.

    Only label, local interval, effective dates and active/revoked status may
    change. Identity, venue, weekday and timezone are immutable in this slice.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not isinstance(current, dict):
        raise ValueError("current preference required")
    if (getattr(principal, "venue_id", None) != current.get("venue_id")
            or getattr(principal, "staff_id", None) != current.get("employee_id")
            or not getattr(principal, "actor_id", None)):
        raise PermissionError("preference owner and venue required")
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("expected_revision must be a positive integer")
    if current.get("revision") != expected_revision:
        raise RuntimeError("preference revision conflict")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event_id required")
    if not isinstance(changes, dict) or not changes:
        raise ValueError("non-empty changes required")
    allowed = {"local_start", "local_end", "starts_on", "ends_on", "label", "status"}
    if set(changes) - allowed:
        raise ValueError("immutable or unsupported preference field")
    if current.get("status") != "active":
        raise ValueError("only active preferences may be revised")
    if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
        raise ValueError("recorded_at must be timezone-aware")

    updated = dict(current)
    updated.update(changes)
    # Reuse the canonical creation validator for interval/date/timezone-independent
    # shape checks while preserving immutable identity fields.
    from datetime import date, time
    try:
        start = time.fromisoformat(updated["local_start"])
        end = time.fromisoformat(updated["local_end"])
        starts = date.fromisoformat(updated["starts_on"])
        ends = date.fromisoformat(updated["ends_on"]) if updated.get("ends_on") else None
    except (KeyError, TypeError, ValueError):
        raise ValueError("invalid preference interval or effective dates") from None
    if start.tzinfo is not None or end.tzinfo is not None or end <= start:
        raise ValueError("invalid same-day local interval")
    if ends is not None and ends < starts:
        raise ValueError("ends_on cannot precede starts_on")
    if not isinstance(updated.get("label"), str) or len(updated["label"].strip()) > 80:
        raise ValueError("invalid preference label")
    if updated.get("status") not in {"active", "revoked"}:
        raise ValueError("status must be active or revoked")
    updated["label"] = updated["label"].strip()
    updated["revision"] = expected_revision + 1

    event = {
        "event_id": event_id.strip(),
        "preference_id": current.get("preference_id"),
        "venue_id": current.get("venue_id"),
        "employee_id": current.get("employee_id"),
        "action": "revoked" if updated["status"] == "revoked" else "revised",
        "actor_id": principal.actor_id,
        "recorded_at_utc": recorded_at.astimezone(timezone.utc).isoformat(),
        "previous_revision": expected_revision,
        "revision": updated["revision"],
    }
    return updated, event
