"""Employee self-service projection of recorded work intervals.

Only trusted, venue-scoped kiosk events and manager-approved corrections may
be supplied by the caller. Open intervals remain open; this module does not
infer clock-outs, subtract breaks, calculate pay, or determine legal compliance.
"""
from datetime import datetime, timezone


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def employee_work_time_read(*, principal, events, adjustments, decisions,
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

    start, end = _utc(start_at, "start_at"), _utc(end_at, "end_at")
    generated = _utc(generated_at, "generated_at")
    if end <= start or (end - start).total_seconds() > 93 * 86400:
        raise ValueError("work-time window must be positive and at most 93 days")

    source = {}
    for row in events:
        if row.get("venue_id") != venue_id or row.get("staff_id") != staff_id:
            continue
        event_id, shift_id, kind = row.get("event_id"), row.get("shift_id"), row.get("event_type")
        if not isinstance(event_id, str) or not event_id.strip() or event_id in source:
            raise ValueError("missing or duplicate own attendance event id")
        if not isinstance(shift_id, str) or not shift_id.strip():
            raise ValueError("trusted shift id required")
        if kind not in {"clock_in", "clock_out"}:
            continue
        occurred = _utc(row.get("occurred_at"), "occurred_at")
        recorded = _utc(row.get("recorded_at"), "recorded_at")
        source[event_id] = (row, occurred, recorded)

    decision_map = {}
    for decision in decisions:
        decision_id = decision.get("decision_id")
        if not isinstance(decision_id, str) or not decision_id.strip() or decision_id in decision_map:
            raise ValueError("missing or duplicate correction decision")
        decision_map[decision_id] = decision

    corrections = {}
    for adjustment in adjustments:
        if adjustment.get("venue_id") != venue_id or adjustment.get("staff_id") != staff_id:
            continue
        event_id = adjustment.get("original_event_id")
        if event_id not in source or event_id in corrections:
            raise ValueError("correction source missing or duplicated")
        decision = decision_map.get(adjustment.get("decision_id"))
        if (decision is None or decision.get("decision") != "approved"
                or decision.get("venue_id") != venue_id
                or decision.get("request_id") != adjustment.get("request_id")):
            raise ValueError("correction lacks matching manager approval")
        corrected = _utc(adjustment.get("corrected_at"), "corrected_at")
        corrections[event_id] = (decision, corrected)

    streams = {}
    for event_id, (row, occurred, recorded) in source.items():
        approved = corrections.get(event_id)
        effective = approved[1] if approved else occurred
        streams.setdefault(row["shift_id"], []).append(
            (effective, event_id, row["event_type"], recorded, bool(approved))
        )

    intervals = []
    for shift_id, stream in streams.items():
        stream.sort(key=lambda item: (item[0], item[1]))
        active = None
        previous = None
        for instant, event_id, kind, recorded, corrected in stream:
            if previous is not None and instant <= previous:
                raise ValueError("attendance events must be strictly chronological within a shift")
            previous = instant
            if kind == "clock_in":
                if active is not None:
                    raise ValueError("clock-in already active for shift")
                active = (instant, event_id, recorded, corrected)
                continue
            if active is None:
                raise ValueError("clock-out without an active clock-in")
            began, start_id, start_recorded, start_corrected = active
            if instant <= began:
                raise ValueError("clock-out must follow clock-in")
            intervals.append({
                "shift_id": shift_id,
                "started_at": began.isoformat(),
                "ended_at": instant.isoformat(),
                "duration_seconds": int((instant - began).total_seconds()),
                "status": "completed",
                "clock_in_event_id": start_id,
                "clock_out_event_id": event_id,
                "correction_status": "approved" if (start_corrected or corrected) else "none",
            })
            active = None
        if active is not None:
            began, start_id, _, corrected = active
            intervals.append({
                "shift_id": shift_id,
                "started_at": began.isoformat(),
                "ended_at": None,
                "duration_seconds": None,
                "status": "in_progress",
                "clock_in_event_id": start_id,
                "clock_out_event_id": None,
                "correction_status": "approved" if corrected else "none",
            })

    def overlaps(item):
        began = datetime.fromisoformat(item["started_at"])
        finished = datetime.fromisoformat(item["ended_at"]) if item["ended_at"] else None
        return began <= end and (finished is None or finished >= start)

    intervals = [item for item in intervals if overlaps(item)]
    intervals.sort(key=lambda item: (item["started_at"], item["shift_id"], item["clock_in_event_id"]))
    selected = intervals[:limit]
    return {
        "intervals": selected,
        "count": len(selected),
        "completed_recorded_seconds": sum(
            item["duration_seconds"] for item in selected if item["status"] == "completed"
        ),
        "open_interval_count": sum(item["status"] == "in_progress" for item in selected),
        "window": {"start_at": start.isoformat(), "end_at": end.isoformat()},
        "generated_at": generated.isoformat(),
        "data_scope": "own_recorded_work_intervals_only",
        "semantics": (
            "read_only; open intervals have no inferred end; breaks are separate; "
            "no payroll or legal-compliance conclusion"
        ),
    }
