"""Advisory inter-shift rest review for trusted, venue-scoped roster rows.

This is not a legal compliance determination or a publish authorization gate.
The caller supplies the venue's validated policy threshold; exceptions and
sector-specific derogations remain subject to human/legal review.
"""
from datetime import timezone


def review_inter_shift_rest(*, venue_id, shifts, minimum_rest_minutes):
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("trusted venue_id required")
    if (isinstance(minimum_rest_minutes, bool) or
            not isinstance(minimum_rest_minutes, int) or minimum_rest_minutes <= 0):
        raise ValueError("minimum_rest_minutes must be a positive integer policy value")
    if not isinstance(shifts, (list, tuple)):
        raise ValueError("shifts must be a trusted sequence")

    scoped = []
    seen = set()
    for row in shifts:
        if not isinstance(row, dict):
            raise ValueError("shift rows must be mappings")
        if row.get("venue_id") != venue_id:
            raise PermissionError("cross-venue shift input rejected")
        ident, staff = row.get("id"), row.get("staff_id")
        start, end = row.get("start_utc"), row.get("end_utc")
        if not isinstance(ident, str) or not ident or ident in seen:
            raise ValueError("missing or duplicate shift ID")
        if not isinstance(staff, str) or not staff:
            raise ValueError("trusted staff_id required")
        if (start is None or end is None or start.tzinfo is None or start.utcoffset() is None
                or end.tzinfo is None or end.utcoffset() is None or end <= start):
            raise ValueError("invalid timezone-aware shift interval")
        seen.add(ident)
        scoped.append((staff, start.astimezone(timezone.utc), end.astimezone(timezone.utc), ident))

    scoped.sort(key=lambda item: (item[0], item[1], item[3]))
    reviews = []
    previous_staff = previous_id = None
    previous_end = None
    for staff, start, end, ident in scoped:
        if staff == previous_staff:
            minutes = int((start - previous_end).total_seconds() // 60)
            if minutes < minimum_rest_minutes:
                reviews.append({
                    "staff_id": staff,
                    "shift_ids": [previous_id, ident],
                    "rest_minutes": minutes,
                    "required_rest_minutes": minimum_rest_minutes,
                    "state": "review_required",
                    "reason": "overlap" if minutes < 0 else "short_rest",
                })
            if end > previous_end:
                previous_end, previous_id = end, ident
        else:
            previous_staff, previous_end, previous_id = staff, end, ident
    return {"venue_id": venue_id, "policy_threshold_minutes": minimum_rest_minutes,
            "state": "advisory_only", "reviews": reviews}
