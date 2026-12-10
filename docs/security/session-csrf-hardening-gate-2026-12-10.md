# Session and CSRF hardening gate (2026-12-10)

## Status and scope

Architecture-only milestone. The verified repository README describes a framework-neutral `horeca_ops` KPI slice and explicitly says it has no public HTTP endpoint; authentication, RBAC, venue resolution and live adapters remain release-gated. No HTTP/session implementation was found in the accessible repository files during this run. This document therefore defines an implementation gate; it does not claim that sessions or CSRF defenses are implemented.

## Required session contract

- Use opaque, cryptographically random server-side session identifiers. Store only a keyed hash of the identifier server-side; never put identity, role or venue authority in a client-readable token.
- Resolve the staff principal, active status, role grants and venue membership from trusted server-side records on every authenticated request (or from a revocable server-side session record with bounded freshness).
- Issue cookies with `Secure`, `HttpOnly`, `SameSite=Lax` (or stricter where compatible), host-only scope, and `Path=/`; omit `Domain`. Require HTTPS outside local development.
- Rotate the session identifier after login, privilege/venue changes and reauthentication. Revoke server-side on logout, offboarding, credential reset and administrative revocation. Expire idle and absolute lifetimes; reject expired/revoked sessions.
- Never accept venue ID, staff ID, role or permissions from request bodies/headers as authority. Derive venue scope from the authenticated server-side principal and verify membership for every object access.

## CSRF and browser-origin contract

- For cookie-authenticated state-changing requests, require a synchronizer CSRF token bound to the server-side session. Deliver it only to the same-origin application and compare in constant time.
- Require an exact allow-listed `Origin` on unsafe browser methods; reject absent or mismatched origins for browser cookie flows. Treat `Referer` only as a carefully validated fallback if explicitly designed; do not use substring host matching.
- Reject state changes over GET/HEAD. Apply CSRF checks to POST, PUT, PATCH and DELETE, including logout and administrative mutations.
- SameSite cookies and CORS are defense-in-depth, not substitutes for CSRF validation. Do not enable wildcard credentialed CORS.
- Provide a separate, explicitly authenticated non-browser service authentication design if required; do not silently exempt requests based on a caller-supplied header.

## Abuse and secret handling

- Rate-limit login and session-creation attempts by multiple privacy-conscious dimensions; return generic authentication errors and avoid account enumeration.
- Keep session signing/hash keys outside the repository and logs. No default secrets, production credentials, real staff records or customer data in fixtures.
- Log security events with correlation IDs and minimal metadata; never log raw session IDs, CSRF tokens, passwords or authorization headers.

## Minimum implementation tests before any HTTP exposure

1. Cookie flags and host-only scope are asserted in response tests.
2. Login rotates an anonymous/pre-auth session; logout invalidates the server-side session immediately.
3. Expired, revoked, malformed and unknown sessions receive 401; no fallback to client-supplied identity.
4. Missing, invalid and cross-session CSRF tokens are rejected for every unsafe method; a valid token succeeds.
5. Exact allowed Origin succeeds; hostile, lookalike and absent Origin are rejected for browser mutation requests.
6. GET cannot mutate state; credentialed CORS never reflects arbitrary origins.
7. Cross-venue reads and writes fail even with a valid session; role-denied operations fail closed.
8. Login throttling and generic error responses are verified without locking out unrelated tenants.
9. Tests use synthetic principals and isolated temporary storage; secret scanning and fixture review pass.

## Release gate

Do not expose a public FastAPI or other HTTP backend until session lifecycle, CSRF, authentication, authorization, server-derived tenant isolation, secret hygiene and the above focused tests are implemented and verified. Keep integrations mocked and the application offline/local meanwhile. No external accounts, paid services, deployment or real data are authorized by this milestone.

## Next dependency

Inspect the complete current `develop` tree and existing Python framework before implementation. Then implement the session store and lifecycle in the actual framework, followed by CSRF middleware and the focused negative tests. Coordinate with the roster/KPI work without introducing mobile punches; HORECA Time remains kiosk-only.
