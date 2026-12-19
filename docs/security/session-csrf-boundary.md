# Session and CSRF boundary — implementation gate

Status: design-only gate; no HTTP/session implementation is verified in this repository snapshot.
Date: 2026-12-11
Scope: browser session lifecycle and cross-site request forgery controls for a future authenticated Python API.

## Trust boundary

The browser is an untrusted client. A venue identifier supplied in a path, query, header, form, or JSON body is never an authority source. Resolve the active venue from the authenticated server-side principal and its current venue grants on every request. Reject requests when the principal, session, venue grant, or required role is absent or revoked.

Do not add a public endpoint until the Python application, identity store, session persistence, authorization middleware, and deployment configuration can be inspected and tested together. This document does not assert that any of those components currently exist.

## Session contract

- Generate opaque session identifiers with a cryptographically secure random generator; store only a keyed hash of the token server-side.
- Set cookies with `HttpOnly; Secure; SameSite=Lax; Path=/`; omit `Domain`. Use a host-only cookie. Production must use HTTPS; local development may use an explicitly isolated localhost configuration.
- Rotate the session identifier after authentication, privilege elevation, and venue-context changes. Invalidate the previous identifier atomically.
- Enforce idle and absolute expiry server-side. Check revocation and expiry on every authenticated request; logout revokes the server record before clearing the cookie.
- Never put session tokens in URLs, localStorage, analytics, logs, error messages, or client-visible API payloads.
- Password reset, account recovery, and MFA are separate security work and must not be implied by this session design.

## CSRF contract

- Require a synchronizer CSRF token bound to the server-side session for every state-changing browser request, including JSON requests.
- Deliver the CSRF token through an authenticated same-origin mechanism and keep it out of cookies readable by cross-site contexts where practical. Compare tokens in constant time.
- Validate `Origin` against an explicit configured allowlist for unsafe methods. If Origin is absent, apply a documented strict Referer fallback; otherwise reject. Never derive the allowlist from the request Host header.
- Reject unsafe cross-site requests even when SameSite cookies are present. SameSite is defense in depth, not the sole CSRF control.
- GET, HEAD, and OPTIONS must be side-effect free. State-changing actions use POST, PUT, PATCH, or DELETE and require both CSRF and authorization checks.
- CORS must not allow credentialed requests from wildcard or reflected arbitrary origins. No permissive development fallback may reach production.

## Abuse and failure handling

- Rate-limit login, session creation, CSRF-token issuance, and recovery endpoints by privacy-preserving account and network dimensions; avoid permanent account lockout that enables denial of service.
- Return generic authentication failures. Do not disclose whether an account or venue exists.
- Fail closed if session storage, signing/key material, venue grants, or origin configuration is unavailable.
- Keep secrets out of source control. Rotate compromised session-signing and CSRF secrets with an explicit invalidation plan.

## Required focused tests before any route is exposed

1. Missing, malformed, expired, revoked, and rotated session identifiers are rejected.
2. Logout revokes the server-side session; replaying the old cookie fails.
3. Session fixation: pre-authentication identifier is not retained after login.
4. Missing, invalid, wrong-session, and replayed CSRF tokens are rejected for every unsafe method.
5. Cross-origin and absent-Origin unsafe requests are rejected according to the configured fallback policy.
6. Same-origin valid CSRF requests pass only when the principal has the required role.
7. GET/HEAD/OPTIONS do not mutate state.
8. Credentialed CORS rejects wildcard, null, and unapproved origins.
9. Revoking a venue grant takes effect on the next request; client-supplied venue IDs cannot cross tenant boundaries.
10. Session-store or configuration failures return a safe error and do not bypass authentication.

## Release blockers

- No verified Python HTTP application, session store, authentication middleware, CSRF middleware, or test harness is present in the inspected repository snapshot.
- No deployment is authorized by this artifact. Do not expose a backend or configure real credentials.
- No real staff/customer data, payment activity, external messages, paid services, or additional spending are permitted.

## Next implementation dependency

Recover or add the actual Python HTTP application and test harness on `develop`. Implement session persistence and authentication first, then CSRF/origin middleware and the focused tests above. Only after those tests and tenant/RBAC checks pass may the authenticated operational roster and KPI routes be considered for exposure.
