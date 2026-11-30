"""Offline manager-only roster preview fingerprint; not an authorization or publication."""
import hashlib
import json
from datetime import datetime, timezone


def preview_token(*, principal, revision, shifts):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    if type(revision) is not int or revision < 0:
        raise ValueError("invalid revision")
    seen, rows = set(), []
    for shift in shifts:
        if shift["venue_id"] != venue:
            continue
        sid, staff, station = (shift[k] for k in ("id", "staff_id", "station"))
        if any(not isinstance(v, str) or not v.strip() for v in (sid, staff, station)) or sid in seen:
            raise ValueError("invalid shift identity")
        seen.add(sid)
        start, end = shift["start_utc"], shift["end_utc"]
        if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (start, end)):
            raise ValueError("aware shift times required")
        a, b = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        if a >= b:
            raise ValueError("invalid shift interval")
        rows.append((sid, staff, station, a.isoformat(), b.isoformat()))
    payload = json.dumps([venue, revision, sorted(rows)], separators=(",", ":"), ensure_ascii=False)
    return {"venue_id": venue, "revision": revision, "fingerprint_sha256": hashlib.sha256(payload.encode()).hexdigest(),
            "source": "scheduled_shifts_only", "actual_presence": "unknown", "publishes": False}
