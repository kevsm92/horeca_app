"""Minimal security response headers for private HORECA HTTP adapters.

Headers are transport hardening only. They do not replace authentication,
authorization, CSRF/origin policy, session revocation, rate limiting, or
deployment review.
"""

SECURITY_HEADERS = (
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
    ("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"),
)


def add_security_headers(headers):
    """Return a new header list with stable API security defaults."""
    if not isinstance(headers, list):
        raise TypeError("headers must be a list")
    result = list(headers)
    existing = {name.lower() for name, _ in result}
    for name, value in SECURITY_HEADERS:
        if name.lower() not in existing:
            result.append((name, value))
    return result
