"""Pure, read-only effective attendance projection over immutable kiosk events.

Call only after the caller has resolved and authorized venue/staff scope.
This module does not write source tables, calculate pay, or certify compliance.
"""
from datetime import datetime, timezone


class ProjectionIntegrityError(ValueError):
    """The source or correction graph cannot be interpreted safely."""


def _instant(value, field):
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ProjectionIntegrityError(f"invalid {field}") from None
    else:
        raise ProjectionIntegrityError(f"invalid {field}")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ProjectionIntegrityError(f"{field} must be timezone-aware")
    return parsed.astimezone(timezone.utc)


def project_effective_attendance(*, venue_id, staff_id, source_events,
                                 adjustments, decisions, generated_at):
    """Return original and approved-corrected views without mutating inputs.

    Inputs are mappings using the SQLite domain column names. The caller must
    provide one employee and venue scope. Foreign references fail closed.
    """
    if not all(isinstance(v, str) and v.strip() for v in (venue_id, staff_id)):
        raise ValueError("venue_id and staff_id are required")
    generated = _instant(generated_at, "generated_at")
    events = {}
    for row in source_events:
        if row.get("venue_id") != venue_id or row.get("staff_id") != staff_id:
            raise ProjectionIntegrityError("source scope mismatch")
        event_id = row.get("event_id")
        if not isinstance(event_id, str) or not event_id or event_id in events:
            raise ProjectionIntegrityError("missing or duplicate source event")
        if row.get("event_type") not in {"clock_in", "clock_out", "break_start", "break_end"}:
            raise ProjectionIntegrityError("unsupported source event type")
        events[event_id] = row

    decisions_by_id = {}
    for row in decisions:
        decision_id = row.get("decision_id")
        if not isinstance(decision_id, str) or not decision_id or decision_id in decisions_by_id:
            raise ProjectionIntegrityError("missing or duplicate decision")
        decisions_by_id[decision_id] = row

    by_event = {}
    for row in adjustments:
        if row.get("venue_id") != venue_id or row.get("staff_id") != staff_id:
            # Do not reveal whether the foreign event exists.
            raise ProjectionIntegrityError("adjustment scope mismatch")
        event_id = row.get("original_event_id")
        if event_id not in events:
            raise ProjectionIntegrityError("adjustment source missing")
        if event_id in by_event:
            raise ProjectionIntegrityError("multiple adjustments for source event")
        decision = decisions_by_id.get(row.get("decision_id"))
        if (decision is None or decision.get("decision") != "approved"
                or decision.get("venue_id") != venue_id
                or decision.get("request_id") != row.get("request_id")):
            raise ProjectionIntegrityError("adjustment lacks matching approval")
        by_event[event_id] = (row, decision)

    source_order = []
    effective = []
    for event_id, row in events.items():
        occurred = _instant(row.get("occurred_at"), "occurred_at")
        recorded = _instant(row.get("recorded_at"), "recorded_at")
        pair = by_event.get(event_id)
        corrected = _instant(pair[0].get("corrected_at"), "corrected_at") if pair else occurred
        source_item = {
            "event_id": event_id, "event_type": row["event_type"],
            "occurred_at": occurred, "recorded_at": recorded,
            "source": row.get("source"), "schema_version": row.get("schema_version"),
        }
        source_order.append(source_item)
        effective.append({
            "event_id": event_id, "event_type": row["event_type"],
            "effective_at": corrected,
            "adjustment_id": pair[0].get("adjustment_id") if pair else None,
            "request_id": pair[0].get("request_id") if pair else None,
            "decision_id": pair[1].get("decision_id") if pair else None,
            "reviewer_id": pair[1].get("manager_id") if pair else None,
            "decided_at": _instant(pair[1].get("decided_at"), "decided_at") if pair else None,
            "decision_reason": pair[1].get("reason") if pair else None,
        })
    source_order.sort(key=lambda x: (x["recorded_at"], x["event_id"]))
    effective.sort(key=lambda x: (x["effective_at"], x["event_id"]))

    state = "off"
    break_start = None
    breaks = []
    integrity = "consistent"
    previous = None
    for event in effective:
        instant = event["effective_at"]
        if previous is not None and instant == previous:
            integrity = "inconsistent"
        previous = instant
        kind = event["event_type"]
        valid = (
            (kind == "clock_in" and state == "off")
            or (kind == "break_start" and state == "working")
            or (kind == "break_end" and state == "on_break")
            or (kind == "clock_out" and state == "working")
        )
        if not valid:
            integrity = "inconsistent"
            continue
        if kind == "clock_in":
            state = "working"
        elif kind == "break_start":
            state, break_start = "on_break", event
        elif kind == "break_end":
            breaks.append({
                "started_at": break_start["effective_at"],
                "ended_at": instant,
                "duration_seconds": int((instant - break_start["effective_at"]).total_seconds()),
                "start_event_id": break_start["event_id"],
                "end_event_id": event["event_id"],
            })
            state, break_start = "working", None
        else:
            state = "off"

    if break_start is not None:
        breaks.append({
            "started_at": break_start["effective_at"], "ended_at": None,
            "duration_seconds": None, "start_event_id": break_start["event_id"],
            "end_event_id": None,
        })
    return {
        "source_events": source_order, "effective_events": effective,
        "break_intervals": breaks, "attendance_state": state,
        "integrity_status": integrity, "generated_at": generated,
    }
