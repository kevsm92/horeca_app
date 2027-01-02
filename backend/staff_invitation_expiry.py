"""Pure, server-time invitation expiry transition proposal.

The caller must persist this proposal with a status/revision compare-and-swap
and append its audit event in the same transaction. This module does not
perform persistence or run a background job.
"""
from datetime import datetime, timezone


def _utc(value, name):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def propose_expiry(*, status, expires_at, now, revision, expected_revision):
    """Return an immutable-style update proposal only when pending and expired."""
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        raise ValueError("revision must be a positive integer")
    if revision != expected_revision:
        raise ValueError("invitation revision conflict")
    expiry = _utc(expires_at, "expires_at")
    occurred = _utc(now, "now")
    if status != "pending" or occurred < expiry:
        return None
    return {
        "status": "expired",
        "expired_at_utc": occurred.isoformat(),
        "revision": revision + 1,
    }
