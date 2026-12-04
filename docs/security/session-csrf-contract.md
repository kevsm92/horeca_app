# Session and CSRF hardening contract (offline design)

**Status:** design-only gate; not an implemented authentication mechanism.  
**Scope:** browser sessions for a future authenticated Python HTTP application.  
**Data:** synthetic only. No public endpoint, external identity provider, or live integration is enabled.

## Verified baseline and reason for this increment

The current `develop` README describes the operational KPI slice as framework-neutral and explicitly says it does not expose a public HTTP endpoint; authentication, RBAC, venue resolution, and live adapters remain release-gated. The verified frontend roster commit is `05db6f6bb4d228eb064693e6c94a785779acd87e` and is a browser-only fictional schedule. Therefore this milestone defines the minimum session/CSRF contract rather than pretending cookie middleware can safely be attached to a verified HTTP application.

## Required session properties

- Generate an opaque, cryptographically random session identifier with at least 256 bits of entropy. Store only a one-way digest server-side; never encode user, role, or venue claims in the browser token.
- Set the cookie as `__Host-horeca_session` with `Secure`, `HttpOnly`, `Path=/`, no `Domain`, and `SameSite=Lax` (or stricter where navigation flows permit). Require HTTPS in any deployed environment. Local HTTP development must use an explicitly separate non-production cookie configuration.
- Rotate the identifier after authentication, privilege elevation, and venue-context changes. Revoke the prior identifier atomically. Logout revokes server-side state and expires the cookie.
- Enforce idle and absolute expiry server-side. Expiry and revocation must fail closed; an unknown, expired, revoked, or malformed token receives no authenticated context.
- Bind session records to one principal and server-resolved venue context. Never accept a venue identifier, role, or permission from cookie contents or trust a client-selected venue without an authorized membership check.
- Keep secrets out of source control, fixtures, logs, URLs, analytics, and error messages. Do not log raw session IDs or CSRF tokens.

## CSRF requirements for cookie-authenticated mutations

- Require a synchronizer token generated from server-side session state. Deliver it only through an authenticated same-origin response; submit it in a dedicated request header, never in a URL.
- Validate the token with constant-time comparison. Reject absent, malformed, stale, or mismatched tokens before any state mutation.
- For every unsafe method, validate the exact configured Origin against an explicit allowlist. Reject missing or untrusted Origin; do not derive trust from an arbitrary Host or forwarded header.
- Treat `SameSite` as defense in depth, not the CSRF control. GET/HEAD/OPTIONS must remain side-effect free.
- Apply CSRF checks to logout and all state-changing routes, including future roster edits, publish, attendance corrections, menu edits, and payment simulations.

## Abuse controls and browser boundary

- Rate-limit login attempts by both account identifier and network source, using bounded counters and generic failure responses that do not disclose account existence. Add escalating delay; do not permanently lock an account solely on unauthenticated traffic.
- Bound request body size and parsing time. Reject unsupported content types on mutation routes.
- CORS must be disabled unless a documented cross-origin client is required; then use exact origins, credentials only where necessary, and never wildcard origins with credentials.
- Trust proxy headers only from explicitly configured reverse proxies. Configure HSTS only when HTTPS termination is verified.
- Keep session creation, rotation, revocation, and failed-auth events auditable without recording credentials or sensitive payloads.

## Minimum verification gate before enabling routes

1. Unauthenticated requests cannot read or mutate protected resources.
2. Session cookie flags and path/domain constraints are asserted in tests.
3. Session ID changes on login and privilege/venue-context changes; the old ID immediately fails.
4. Logout, expiry, revocation, and concurrent logout fail closed.
5. Missing, invalid, cross-origin, and replayed CSRF tokens are rejected with no database side effects.
6. Safe methods cannot mutate state; untrusted Origin and Host/forwarded-host combinations are rejected.
7. Login throttling is tested without leaking account existence; logs contain no token material.
8. Venue and role authorization is derived server-side and independently tested for cross-tenant denial.
9. Secret scanning and synthetic-data checks pass; production deployment remains blocked until all security gates are verified.

## Explicit non-goals

This document does not create login endpoints, sessions, cookies, CSRF middleware, rate limiting, staff accounts, or a deployable service. It does not authorize public exposure. The next implementation dependency is a verified Python HTTP application and authentication/RBAC design; then implement the contract as middleware and test it against protected routes before any public deployment.
