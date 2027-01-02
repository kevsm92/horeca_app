"""Read-only employee history of exact published-shift receipt acknowledgements.

The caller must supply committed acknowledgement records from a trusted,
append-only ledger and a principal resolved by the server. This projection is
not an HTTP authorization boundary and never implies shift acceptance or
attendance.
"""
from datetime import datetime, timezone


_RECEIPT_MEANING = "receipt_only_not_shift_acceptance"


def _aware_utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _timestamp(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("acknowledged_at must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("acknowledged_at must be an ISO-8601 timestamp") from exc
    return _aware_utc(parsed, "acknowledged_at")


def employee_shift_receipt_history(*, principal, receipts, start_at, end_at,
                                   generated_at, limit=100):
    """Return only the caller's committed receipts within a bounded UTC window.

    Venue/staff identity comes exclusively from the trusted principal. Records
    for other identities are silently excluded. The supplied records must
    already have passed the caller's committed-ledger verification.
    """
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")

    start = _aware_utc(start_at, "start_at")
    end = _aware_utc(end_at, "end_at")
    generated = _aware_utc(generated_at, "generated_at")
    if end <= start or (end - start).total_seconds() > 93 * 86400:
        raise ValueError("receipt window must be positive and at most 93 days")
    if not isinstance(receipts, (list, tuple)):
        raise ValueError("receipts must be a list or tuple")

    selected = []
    seen_acknowledgements = set()
    seen_events = set()
    for receipt in receipts:
        if receipt.get("venue_id") != venue_id or receipt.get("staff_id") != staff_id:
            continue
        acknowledgement_id = receipt.get("acknowledgement_id")
        event_id = receipt.get("event_id")
        shift_id = receipt.get("shift_id")
        for value, field in ((acknowledgement_id, "acknowledgement_id"),
                             (event_id, "event_id"), (shift_id, "shift_id")):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} required")
        if acknowledgement_id in seen_acknowledgements or event_id in seen_events:
            raise ValueError("duplicate receipt or event identifier")
        seen_acknowledgements.add(acknowledgement_id)
        seen_events.add(event_id)

        revision = receipt.get("publication_revision")
        if type(revision) is not int or revision < 1:
            raise ValueError("publication_revision must be a positive integer")
        if receipt.get("meaning") != _RECEIPT_MEANING:
            raise ValueError("receipt meaning is invalid")
        instant = _timestamp(receipt.get("acknowledged_at"))
        if not start <= instant < end:
            continue
        selected.append((instant, acknowledgement_id, {
            "acknowledgement_id": acknowledgement_id,
            "event_id": event_id,
            "shift_id": shift_id,
            "publication_revision": revision,
            "acknowledged_at": instant.isoformat(),
            "meaning": _RECEIPT_MEANING,
        }))

    selected.sort(key=lambda item: (item[0], item[1]), reverse=True)
    items = [item[2] for item in selected[:limit]]
    return {
        "receipts": items,
        "count": len(items),
        "window": {"start_at": start.isoformat(), "end_at": end.isoformat()},
        "generated_at": generated.isoformat(),
        "data_scope": "own_shift_receipts_only",
        "receipt_semantics": _RECEIPT_MEANING,
    }
