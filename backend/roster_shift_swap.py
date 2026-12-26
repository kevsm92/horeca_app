"""Offline manager-only draft shift swap preview; caller must persist with atomic CAS."""
from datetime import datetime


def prepare_shift_swap(*, principal, snapshot, expected_revision, first_id, second_id, staff):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue or not isinstance(snapshot, dict) or snapshot.get("venue_id") != venue:
        raise PermissionError("venue mismatch")
    revision = snapshot.get("revision")
    if type(revision) is not int or revision < 0 or type(expected_revision) is not int or revision != expected_revision:
        raise ValueError("stale or invalid revision")
    if snapshot.get("status") != "draft":
        raise ValueError("only drafts may be changed")
    shifts = snapshot.get("shifts")
    if not isinstance(shifts, list) or not isinstance(staff, list):
        raise ValueError("invalid roster or staff")
    if not isinstance(first_id, str) or not first_id or not isinstance(second_id, str) or not second_id or first_id == second_id:
        raise ValueError("two distinct shift ids required")
    ids = [s.get("id") for s in shifts if isinstance(s, dict)]
    if len(ids) != len(shifts) or any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid or duplicate shifts")
    if ids.count(first_id) != 1 or ids.count(second_id) != 1:
        raise ValueError("shift not found")
    allowed = {s["id"] for s in staff if isinstance(s, dict) and s.get("venue_id") == venue and isinstance(s.get("id"), str)}
    normalized = []
    for shift in shifts:
        if shift.get("venue_id") != venue or shift.get("staff_id") not in allowed:
            raise ValueError("foreign or unknown staff/shift")
        try:
            start = datetime.fromisoformat(shift["start_utc"]) if isinstance(shift["start_utc"], str) else shift["start_utc"]
            end = datetime.fromisoformat(shift["end_utc"]) if isinstance(shift["end_utc"], str) else shift["end_utc"]
        except (KeyError, ValueError, TypeError):
            raise ValueError("invalid interval") from None
        if not isinstance(start, datetime) or not isinstance(end, datetime) or start.tzinfo is None or end.tzinfo is None or start.utcoffset() is None or end.utcoffset() is None or end <= start:
            raise ValueError("invalid interval")
        normalized.append((start, end))
    a, b = ids.index(first_id), ids.index(second_id)
    reassigned = [dict(s) for s in shifts]
    reassigned[a]["staff_id"], reassigned[b]["staff_id"] = reassigned[b]["staff_id"], reassigned[a]["staff_id"]
    for i, shift in enumerate(reassigned):
        for j in range(i + 1, len(reassigned)):
            if shift["staff_id"] == reassigned[j]["staff_id"] and normalized[i][0] < normalized[j][1] and normalized[j][0] < normalized[i][1]:
                raise ValueError("swap creates overlapping staff shifts")
    return {"venue_id": venue, "status": "draft", "expected_revision": revision,
            "next_revision": revision + 1, "requires_atomic_compare_and_swap": True,
            "requires_human_review": True, "shifts": reassigned}
