"""Small, framework-neutral primitives for the future browser-session boundary.

This module does not authenticate users, persist sessions, or expose HTTP routes.
Callers must still resolve principal/venue/permissions server-side.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from urllib.parse import urlsplit


def new_session_token() -> str:
    """Return an opaque URL-safe token with 256 bits of random entropy."""
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    """Return the lowercase SHA-256 digest suitable for indexed storage."""
    if not isinstance(token, str) or not token:
        raise ValueError("token must be a non-empty string")
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def csrf_token_matches(expected: str, supplied: str) -> bool:
    """Compare session-bound CSRF values without content-dependent timing."""
    if not isinstance(expected, str) or not isinstance(supplied, str):
        return False
    if not expected or not supplied:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), supplied.encode("utf-8"))


def origin_is_allowed(origin: str | None, allowed_origins: set[str] | frozenset[str]) -> bool:
    """Accept only exact HTTPS origins; reject opaque, malformed, and path-bearing values."""
    if not isinstance(origin, str) or not origin or origin == "null":
        return False
    try:
        parsed = urlsplit(origin)
        if parsed.scheme != "https" or not parsed.hostname:
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        if parsed.path or parsed.query or parsed.fragment:
            return False
        port = parsed.port
        host = parsed.hostname.lower()
        normalized = f"https://{host}" if port in (None, 443) else f"https://{host}:{port}"
    except (ValueError, UnicodeError):
        return False
    return normalized in allowed_origins


def session_cookie_header(token: str, max_age_seconds: int) -> str:
    """Serialize the production host-only session cookie; never accept caller flags."""
    if not isinstance(token, str) or not token or any(
        c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-"
        for c in token
    ):
        raise ValueError("session token must be URL-safe base64 text")
    if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int) or max_age_seconds <= 0:
        raise ValueError("max_age_seconds must be a positive integer")
    return (
        f"__Host-horeca_session={token}; Path=/; Max-Age={max_age_seconds}; "
        "Secure; HttpOnly; SameSite=Lax"
    )


def clear_session_cookie_header() -> str:
    """Expire the same host-only cookie using identical security attributes."""
    return "__Host-horeca_session=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Lax"
