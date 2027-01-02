"""Read-only overlap warnings for staff availability requests.

This is advisory only: it never changes a request, creates a shift, or makes
an approval decision. Callers must supply venue-scoped, trusted shift rows.
"""
from datetime import datetime, timezone

_EXCLUDED_SHIFT_STATES = frozenset({"cancelled", "canceled", "voided", "deleted"})


def _instant(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def find_availability_shift_overlaps(*, request, shifts):
    """Return minimal overlap facts for same-venue, same-employee active shifts.

    Intervals are half-open [start, end), so adjacent shifts do not conflict.
    An empty result means no overlap in the supplied trusted dataset, not that
    the employee is otherwise available. Missing source data must be handled by
    the caller as unavailable, not passed as an empty list.
    """
    venue_id = request.get("venue_id")
    staff_id = request.get("staff_id")
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("request venue is required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise ValueError("request staff identity is required")
    start = _instant(request.get("starts_at"), "request starts_at")
    end = _instant(request.get("ends_at"), "request ends_at")
    if end <= start:
        raise ValueError("request interval must be positive")

    conflicts = []
    for shift in shifts:
        if shift.get("venue_id") != venue_id or shift.get("staff_id") != staff_id:
            continue
        if shift.get("status", "").lower() in _EXCLUDED_SHIFT_STATES:
            continue
        shift_id = shift.get("shift_id")
        if not isinstance(shift_id, str) or not shift_id.strip():
            raise ValueError("matching shift requires stable shift_id")
        shift_start = _instant(shift.get("starts_at"), "shift starts_at")
        shift_end = _instant(shift.get("ends_at"), "shift ends_at")
        if shift_end <= shift_start:
            raise ValueError("shift interval must be positive")
        overlap_start = max(start, shift_start)
        overlap_end = min(end, shift_end)
        if overlap_start < overlap_end:
            conflicts.append({
                "shift_id": shift_id,
                "overlap_starts_at": overlap_start.isoformat(),
                "overlap_ends_at": overlap_end.isoformat(),
            })
    conflicts.sort(key=lambda item: (item["overlap_starts_at"], item["shift_id"]))
    return {"has_conflicts": bool(conflicts), "conflicts": conflicts,
            "decision": "human_review_required" if conflicts else "no_overlap_found"}
