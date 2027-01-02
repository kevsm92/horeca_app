"""Read-only employee self-service projection of recorded break intervals.

The caller must supply trusted, venue-scoped ledger events and manager-approved
corrections. This module does not infer missed breaks, assess legal compliance,
or calculate payroll. An open break remains open; it is never assigned an
assumed end time.
"""
from datetime import datetime, timezone


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def employee_break_read(*, principal, events, adjustments, decisions,
                        start_at, end_at, generated_at, limit=200):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("limit must be an integer between 1 and 500")
    start = _utc(start_at, "start_at")
    end = _utc(end_at, "end_at")
    generated = _utc(generated_at, "generated_at")
    if end <= start or (end - start).total_seconds() > 93 * 86400:
        raise ValueError("break window must be positive and at most 93 days")

    source = {}
    for row in events:
        if row.get("venue_id") != venue_id or row.get("staff_id") != staff_id:
            continue
        kind = row.get("event_type")
        if kind not in {"break_start", "break_end"}:
            continue
        event_id = row.get("event_id")
        shift_id = row.get("shift_id")
        if not isinstance(event_id, str) or not event_id.strip() or event_id in source:
            raise ValueError("missing or duplicate own break event id")
        if not isinstance(shift_id, str) or not shift_id.strip():
            raise ValueError("trusted shift id required for break event")
        occurred = _utc(row.get("occurred_at"), "occurred_at")
        source[event_id] = (row, occurred)

    decision_map = {}
    for decision in decisions:
        did = decision.get("decision_id")
        if not isinstance(did, str) or not did.strip() or did in decision_map:
            raise ValueError("missing or duplicate correction decision")
        decision_map[did] = decision

    corrections = {}
    for adjustment in adjustments:
        if adjustment.get("venue_id") != venue_id or adjustment.get("staff_id") != staff_id:
            continue
        event_id = adjustment.get("original_event_id")
        if event_id not in source:
            raise ValueError("break correction source event missing")
        if event_id in corrections:
            raise ValueError("multiple corrections for break event")
        decision = decision_map.get(adjustment.get("decision_id"))
        if (decision is None or decision.get("decision") != "approved"
                or decision.get("venue_id") != venue_id
                or decision.get("request_id") != adjustment.get("request_id")):
            raise ValueError("break correction lacks matching manager approval")
        corrected = _utc(adjustment.get("corrected_at"), "corrected_at")
        corrections[event_id] = (decision, corrected)

    streams = {}
    for event_id, (row, occurred) in source.items():
        approved = corrections.get(event_id)
        effective = approved[1] if approved else occurred
        shift_id = row["shift_id"]
        streams.setdefault(shift_id, []).append((effective, event_id, row["event_type"], bool(approved)))

    intervals = []
    for shift_id, stream in streams.items():
        stream.sort(key=lambda item: (item[0], item[1]))
        active = None
        previous = None
        for instant, event_id, kind, corrected in stream:
            if previous is not None and instant <= previous:
                raise ValueError("break events must be strictly chronological within a shift")
            previous = instant
            if kind == "break_start":
                if active is not None:
                    raise ValueError("break already active for shift")
                active = (instant, event_id, corrected)
            else:
                if active is None:
                    raise ValueError("break end without start for shift")
                began, start_id, start_corrected = active
                if instant <= began:
                    raise ValueError("break end must follow start")
                intervals.append({
                    "shift_id": shift_id,
                    "started_at": began.isoformat(),
                    "ended_at": instant.isoformat(),
                    "duration_seconds": int((instant - began).total_seconds()),
                    "status": "completed",
                    "start_event_id": start_id,
                    "end_event_id": event_id,
                    "correction_status": "approved" if (start_corrected or corrected) else "none",
                })
                active = None
        if active is not None:
            began, start_id, start_corrected = active
            intervals.append({
                "shift_id": shift_id,
                "started_at": began.isoformat(),
                "ended_at": None,
                "duration_seconds": None,
                "status": "in_progress",
                "start_event_id": start_id,
                "end_event_id": None,
                "correction_status": "approved" if start_corrected else "none",
            })

    def overlaps(item):
        began = datetime.fromisoformat(item["started_at"])
        finished = datetime.fromisoformat(item["ended_at"]) if item["ended_at"] else None
        return began <= end and (finished is None or finished >= start)

    intervals = [item for item in intervals if overlaps(item)]
    intervals.sort(key=lambda item: (item["started_at"], item["shift_id"], item["start_event_id"]))
    selected = intervals[:limit]
    return {
        "breaks": selected,
        "count": len(selected),
        "completed_duration_seconds": sum(
            item["duration_seconds"] for item in selected if item["status"] == "completed"
        ),
        "open_break_count": sum(item["status"] == "in_progress" for item in selected),
        "window": {"start_at": start.isoformat(), "end_at": end.isoformat()},
        "generated_at": generated.isoformat(),
        "data_scope": "own_recorded_breaks_only",
        "semantics": "read_only; open breaks have no inferred end; no legal or payroll conclusion",
    }
