"""Cryptographic primitives for single-use staff invitation tokens.

Persistence, expiry-state transitions and atomic claim consumption belong to
the repository transaction layer. Never log or persist the raw token.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets


def _aware_utc(value, name):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def token_digest(token):
    """Return a stable SHA-256 digest suitable for indexed storage."""
    if not isinstance(token, str) or not token or len(token) > 256:
        raise ValueError("invalid invitation token")
    try:
        raw = token.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid invitation token") from exc
    return hashlib.sha256(raw).hexdigest()


def issue_invitation_token(*, issued_at, ttl):
    """Generate 256-bit opaque token; return raw value once plus digest/expiry."""
    issued = _aware_utc(issued_at, "issued_at")
    if not isinstance(ttl, timedelta) or ttl <= timedelta(0) or ttl > timedelta(days=7):
        raise ValueError("invitation TTL must be positive and at most seven days")
    raw = secrets.token_urlsafe(32)
    return {
        "token": raw,
        "token_digest": token_digest(raw),
        "issued_at_utc": issued.isoformat(),
        "expires_at_utc": (issued + ttl).isoformat(),
    }


def invitation_token_matches(*, candidate, stored_digest):
    """Constant-time compare; caller must also enforce state and expiry."""
    if not isinstance(stored_digest, str) or len(stored_digest) != 64:
        return False
    try:
        int(stored_digest, 16)
        candidate_digest = token_digest(candidate)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate_digest, stored_digest.lower())


def is_pending_invitation_claimable(*, status, expires_at, now):
    """Check time/state only; does not consume or authorize a claim."""
    if status != "pending":
        return False
    expiry = _aware_utc(expires_at, "expires_at")
    current = _aware_utc(now, "now")
    return current < expiry
