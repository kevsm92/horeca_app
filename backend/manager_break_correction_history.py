"""Venue-scoped manager read model for persisted break-correction decisions.

This is an offline domain adapter, not an HTTP route. It exposes minimal
decision provenance and never mutates source attendance events.
"""
from __future__ import annotations

from datetime import datetime


def manager_break_correction_history(*, principal, db, limit=50, before=None):
    """Read a deterministic, bounded page of manager decisions for one venue.

    `before` is an opaque cursor mapping containing the exact tuple returned by
    the preceding page: decided_at, request_id, revision. Venue scope is always
    derived from the authenticated manager principal.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue_id = getattr(principal, "venue_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100")

    params = [venue_id]
    sql = """SELECT request_id, revision, actor_id, action, decided_at,
                    event_id, payload
             FROM break_correction_decisions
             WHERE venue_id = ?"""
    if before is not None:
        if not isinstance(before, dict) or set(before) != {
            "decided_at", "request_id", "revision"
        }:
            raise ValueError("invalid history cursor")
        timestamp = before["decided_at"]
        request_id = before["request_id"]
        revision = before["revision"]
        if not isinstance(timestamp, str) or not timestamp.strip():
            raise ValueError("invalid history cursor timestamp")
        try:
            parsed = datetime.fromisoformat(timestamp)
        except ValueError:
            raise ValueError("invalid history cursor timestamp") from None
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("history cursor timestamp must be timezone-aware")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("invalid history cursor request id")
        if type(revision) is not int or revision < 2:
            raise ValueError("invalid history cursor revision")
        sql += " AND (decided_at, request_id, revision) < (?, ?, ?)"
        params.extend([timestamp, request_id, revision])

    sql += " ORDER BY decided_at DESC, request_id DESC, revision DESC LIMIT ?"
    params.append(limit + 1)
    rows = db.execute(sql, params).fetchall()
    has_more = len(rows) > limit
    rows = rows[:limit]
    decisions = []
    for request_id, revision, actor_id, action, decided_at, event_id, payload in rows:
        try:
            instant = datetime.fromisoformat(decided_at)
        except (TypeError, ValueError):
            raise ValueError("invalid persisted decision timestamp") from None
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("persisted decision timestamp must be timezone-aware")
        if action not in ("APPROVED", "REJECTED"):
            raise ValueError("invalid persisted decision action")
        decisions.append({
            "request_id": request_id,
            "revision": revision,
            "actor_id": actor_id,
            "action": action,
            "decided_at": decided_at,
            "event_id": event_id,
        })
    next_cursor = None
    if has_more and decisions:
        last = decisions[-1]
        next_cursor = {
            "decided_at": last["decided_at"],
            "request_id": last["request_id"],
            "revision": last["revision"],
        }
    return {
        "decisions": decisions,
        "next_cursor": next_cursor,
        "scope": "manager_venue_break_correction_decisions",
        "source_attendance_mutated": False,
    }
