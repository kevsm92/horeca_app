"""Privacy-minimal employee self-read of qualification status.

The caller supplies trusted, venue-filtered domain records. This projection is
not an evidence store, station-eligibility decision, or HTTP endpoint.
"""
from datetime import datetime, timedelta, timezone

_ALLOWED_STATUS = {"verified", "unverified", "suspended", "revoked"}


def _utc(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def employee_qualification_read(*, principal, records, as_of, limit=100, renewal_window_days=30):
    """Return bounded own-qualification status and a non-authoritative renewal reminder."""
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    venue_id = getattr(principal, "venue_id", None)
    staff_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue identity required")
    if not isinstance(staff_id, str) or not staff_id.strip():
        raise PermissionError("trusted employee identity required")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("limit must be an integer from 1 to 200")
    if type(renewal_window_days) is not int or not 0 <= renewal_window_days <= 365:
        raise ValueError("renewal_window_days must be an integer from 0 to 365")
    now = _utc(as_of, "as_of")
    renewal_cutoff = now + timedelta(days=renewal_window_days)

    own = []
    seen = set()
    for row in records:
        if row.get("venue_id") != venue_id or row.get("staff_id") != staff_id:
            continue
        record_id = row.get("record_id")
        code = row.get("code")
        version = row.get("version")
        status = row.get("status")
        if not all(isinstance(v, str) and v.strip() for v in (record_id, code, version)):
            raise ValueError("qualification identity fields are required")
        if record_id in seen:
            raise ValueError("duplicate own qualification record")
        seen.add(record_id)
        if status not in _ALLOWED_STATUS:
            raise ValueError("unsupported qualification status")
        valid_from = _utc(row.get("valid_from"), "valid_from") if row.get("valid_from") is not None else None
        valid_until = _utc(row.get("valid_until"), "valid_until") if row.get("valid_until") is not None else None
        if valid_from is not None and valid_until is not None and valid_until <= valid_from:
            raise ValueError("qualification validity interval must be positive")
        effective_status = status
        if status == "verified" and valid_from is not None and now < valid_from:
            effective_status = "not_yet_valid"
        elif status == "verified" and valid_until is not None and now > valid_until:
            effective_status = "expired"
        renewal_attention = (
            status == "verified" and valid_until is not None
            and now <= valid_until <= renewal_cutoff
        )
        own.append({
            "record_id": record_id,
            "qualification_code": code,
            "version": version,
            "status": effective_status,
            "valid_from": valid_from.isoformat() if valid_from else None,
            "valid_until": valid_until.isoformat() if valid_until else None,
            "renewal_attention": renewal_attention,
        })
    own.sort(key=lambda item: (item["qualification_code"], item["version"], item["record_id"]))
    return {
        "qualifications": own[:limit],
        "count": min(len(own), limit),
        "as_of": now.isoformat(),
        "renewal_window_days": renewal_window_days,
        "data_scope": "own_qualification_status_only",
        "evidence_scope": "status_metadata_only",
    }
