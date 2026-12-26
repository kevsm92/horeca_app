"""Employee self-read of own recorded attendance and approved corrections.

Read-only, venue/employee scoped projection. Callers must provide trusted records.
"""
from datetime import datetime, timezone


def _aware_utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def employee_attendance_read(*, principal, events, adjustments, decisions,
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
    start = _aware_utc(start_at, "start_at")
    end = _aware_utc(end_at, "end_at")
    generated = _aware_utc(generated_at, "generated_at")
    if end <= start or (end - start).total_seconds() > 93 * 86400:
        raise ValueError("attendance window must be positive and at most 93 days")

    source = {}
    for row in events:
        if row.get("venue_id") != venue_id or row.get("staff_id") != staff_id:
            continue
        event_id = row.get("event_id")
        if not isinstance(event_id, str) or not event_id.strip() or event_id in source:
            raise ValueError("missing or duplicate attendance event id")
        if row.get("event_type") not in {"clock_in", "clock_out", "break_start", "break_end"}:
            raise ValueError("unsupported attendance event type")
        occurred = _aware_utc(row.get("occurred_at"), "occurred_at")
        recorded = _aware_utc(row.get("recorded_at"), "recorded_at")
        source[event_id] = (row, occurred, recorded)

    decision_map = {}
    for decision in decisions:
        did = decision.get("decision_id")
        if not isinstance(did, str) or not did.strip() or did in decision_map:
            raise ValueError("missing or duplicate correction decision")
        decision_map[did] = decision

    correction_map = {}
    for adjustment in adjustments:
        if adjustment.get("venue_id") != venue_id or adjustment.get("staff_id") != staff_id:
            continue
        event_id = adjustment.get("original_event_id")
        if event_id not in source:
            raise ValueError("correction source event missing")
        if event_id in correction_map:
            raise ValueError("multiple corrections for attendance event")
        decision = decision_map.get(adjustment.get("decision_id"))
        if (decision is None or decision.get("decision") != "approved"
                or decision.get("venue_id") != venue_id
                or decision.get("request_id") != adjustment.get("request_id")):
            raise ValueError("correction lacks matching manager approval")
        corrected = _aware_utc(adjustment.get("corrected_at"), "corrected_at")
        correction_map[event_id] = (adjustment, decision, corrected)

    result = []
    for event_id, (row, occurred, recorded) in source.items():
        approved = correction_map.get(event_id)
        effective = approved[2] if approved else occurred
        if not start <= effective <= end:
            continue
        result.append({
            "event_id": event_id,
            "event_type": row["event_type"],
            "recorded_at": recorded.isoformat(),
            "original_occurred_at": occurred.isoformat(),
            "effective_occurred_at": effective.isoformat(),
            "correction_status": "approved" if approved else "none",
            "correction_decision_id": approved[1].get("decision_id") if approved else None,
        })
    result.sort(key=lambda item: (item["effective_occurred_at"], item["event_id"]))
    return {
        "events": result[:limit],
        "window": {"start_at": start.isoformat(), "end_at": end.isoformat()},
        "generated_at": generated.isoformat(),
        "data_scope": "own_attendance_records_only",
        "semantics": "read_only; approved corrections do not rewrite source events",
    }
