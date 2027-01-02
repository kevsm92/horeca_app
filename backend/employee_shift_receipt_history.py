"""Read-only, employee-scoped history of published-shift receipt acknowledgements.

Receipt history is not shift acceptance, attendance, or proof of clock-in.
This is a pure domain projection; HTTP exposure remains separately gated.
"""
from datetime import datetime, timezone


MEANING = "receipt_only_not_shift_acceptance"


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def employee_shift_receipt_history(*, principal, acknowledgements, start_at,
                                   end_at, generated_at, limit=100):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if not getattr(principal, "membership_active", False):
        raise PermissionError("active membership required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("limit must be an integer from 1 to 200")

    start = _utc(start_at, "start_at")
    end = _utc(end_at, "end_at")
    generated = _utc(generated_at, "generated_at")
    if end <= start or (end - start).total_seconds() > 93 * 86400:
        raise ValueError("receipt window must be positive and at most 93 days")

    result = []
    seen = set()
    for receipt in acknowledgements:
        # Filter by trusted principal scope before validating or projecting
        # records belonging to another employee or venue.
        if receipt.get("venue_id") != venue_id or receipt.get("staff_id") != staff_id:
            continue
        receipt_id = receipt.get("acknowledgement_id")
        shift_id = receipt.get("shift_id")
        revision = receipt.get("publication_revision")
        if not isinstance(receipt_id, str) or not receipt_id.strip():
            raise ValueError("own receipt has no acknowledgement id")
        if receipt_id in seen:
            raise ValueError("duplicate own acknowledgement id")
        seen.add(receipt_id)
        if not isinstance(shift_id, str) or not shift_id.strip():
            raise ValueError("own receipt has no shift id")
        if type(revision) is not int or revision < 1:
            raise ValueError("own receipt has invalid publication revision")
        if receipt.get("meaning") != MEANING:
            raise ValueError("receipt meaning is invalid")
        acknowledged = _utc(receipt.get("acknowledged_at"), "acknowledged_at")
        if acknowledged < start or acknowledged >= end:
            continue
        result.append({
            "acknowledgement_id": receipt_id,
            "shift_id": shift_id,
            "publication_revision": revision,
            "acknowledged_at": acknowledged.isoformat(),
            "meaning": MEANING,
        })

    result.sort(key=lambda item: (item["acknowledged_at"], item["acknowledgement_id"]),
                reverse=True)
    page = result[:limit]
    return {
        "receipts": page,
        "count": len(page),
        "has_more": len(result) > limit,
        "window": {"start_at": start.isoformat(), "end_at": end.isoformat()},
        "generated_at": generated.isoformat(),
        "data_scope": "own_shift_receipt_history_only",
    }
