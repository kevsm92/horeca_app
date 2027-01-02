"""Read-only adapter from recurring availability occurrences to roster overlap checks.

The caller supplies rows loaded through trusted, venue-scoped storage after
authentication/RBAC. This module is not a write authorization or publish gate.
"""
from datetime import date, datetime, timezone

from backend.roster_conflicts import roster_conflicts
from backend.staff_recurring_availability_dst import resolve_preference_occurrence


def preview_recurring_availability_conflicts(*, venue_id, staff_id, template,
                                             occurrence_date, shifts):
    """Return exact advisory overlaps for one employee and local occurrence date."""
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("trusted venue_id required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise ValueError("trusted staff_id required")
    if not isinstance(occurrence_date, date) or isinstance(occurrence_date, datetime):
        raise ValueError("occurrence_date must be a calendar date")
    if not isinstance(template, dict):
        raise ValueError("template must be a mapping")
    if template.get("venue_id") != venue_id or template.get("employee_id") != staff_id:
        raise PermissionError("preference scope mismatch")
    kind = template.get("kind")
    if kind not in ("available", "unavailable"):
        raise ValueError("unsupported preference kind")
    if shifts is None:
        raise ValueError("trusted shift source is required; missing data is not an empty roster")
    if not isinstance(shifts, (list, tuple)):
        raise ValueError("shifts must be a trusted sequence")
    occurrence = resolve_preference_occurrence(template, occurrence_date)
    base = {"venue_id": venue_id, "staff_id": staff_id,
            "preference_id": template.get("preference_id"),
            "preference_revision": template.get("revision"),
            "occurrence_date": occurrence_date.isoformat(), "kind": kind,
            "state": "not_applicable", "conflicts": []}
    if occurrence is None:
        return base
    if occurrence["state"] != "preference_resolved":
        base.update({"state": "review_required", "reason": occurrence["reason"]})
        return base
    start = datetime.fromisoformat(occurrence["start"]["utc"])
    end = datetime.fromisoformat(occurrence["end"]["utc"])
    scoped = []
    for shift in shifts:
        if shift.get("venue_id") != venue_id:
            raise PermissionError("cross-venue shift input rejected")
        if shift.get("staff_id") == staff_id:
            scoped.append(shift)
    # Reuse the canonical one-off conflict validator for interval and ID integrity.
    roster_conflicts(scoped, venue_id)
    matches = []
    for shift in scoped:
        shift_start = shift["start_utc"].astimezone(timezone.utc)
        shift_end = shift["end_utc"].astimezone(timezone.utc)
        overlap_start, overlap_end = max(start, shift_start), min(end, shift_end)
        if overlap_start < overlap_end:
            matches.append({"shift_id": shift["id"],
                            "overlap_start_utc": overlap_start.isoformat(),
                            "overlap_end_utc": overlap_end.isoformat()})
    base.update({
        "state": ("informational_match" if kind == "available" and matches else
                  "review_required" if kind == "unavailable" and matches else "no_overlap"),
        "conflicts": matches if kind == "unavailable" else [],
        "matches": matches if kind == "available" else [],
        "occurrence_start_utc": start.isoformat(),
        "occurrence_end_utc": end.isoformat(),
        "preference_unresolved": False,
    })
    return base
