# Session and CSRF hardening gates (2026-12-10)

## Verified baseline and scope

The inspected `develop` branch contains a framework-neutral `horeca_ops` operational-statistics module and its pytest tests. Its README explicitly says there is no public HTTP endpoint; the module has no session, cookie, login, logout, CSRF, or rate-limit implementation. Repository search found no session/CSRF implementation. This milestone therefore records the minimum safe contract for the first Python HTTP adapter; it does not pretend to implement or enable a session stack that does not exist.

## Required design for a future Python HTTP adapter

1. **Session authority**: authenticate credentials only on the server; issue an opaque, cryptographically random session identifier with at least 256 bits of entropy. Persist only a keyed hash of the identifier. Resolve the principal, active status, role grants, and venue memberships server-side on every request. Never accept venue identity or role claims from a browser payload as authority.
2. **Cookie policy**: production cookie must be `Secure; HttpOnly; SameSite=Lax` (use `Strict` where navigation requirements permit), host-only, path `/`, and no `Domain`. Do not put bearer/session tokens in localStorage, URLs, logs, or analytics. Local HTTP development must use an explicitly separate non-production configuration; it is not evidence that production cookie flags work.
3. **Lifecycle**: rotate the session identifier after login and privilege/venue-context changes; invalidate server-side state on logout, password reset, account disablement, and manager revocation. Enforce idle and absolute expiry server-side. Reject expired, revoked, malformed, and unknown identifiers uniformly.
4. **CSRF**: for every state-changing cookie-authenticated request, require a session-bound unpredictable CSRF token in a dedicated header and validate it in constant time. Also validate `Origin` against an explicit configured allowlist; use `Referer` only as a carefully defined fallback. Reject missing, `null`, malformed, and untrusted origins. Never enable credentialed wildcard CORS. GET/HEAD/OPTIONS must remain side-effect-free.
5. **Abuse controls**: apply bounded per-IP and per-account login throttles, generic authentication failure responses, and bounded request/body sizes. Avoid permanent lockouts that enable denial of service; use progressive cooldown and auditable security events without recording secrets.
6. **Authorization boundary**: authentication is not authorization. Resolve venue scope from the authenticated membership, enforce role/permission checks at each route and query, and test cross-venue identifiers as negative cases. Do not expose the framework-neutral aggregate directly over HTTP before this boundary exists.
7. **Secret hygiene**: session-signing/CSRF secrets must be injected at runtime, never committed, logged, or shipped to the React bundle. Fail closed if required production secrets or allowed-origin configuration are absent. No external secret manager or paid dependency is assumed.

## Minimum acceptance tests before any route is exposed

- Cookie flags and host-only behaviour; token absent from response bodies, URLs, browser storage, and logs.
- Login rotates the identifier; logout and manager revocation invalidate it immediately; idle and absolute expiry are enforced.
- Missing/invalid CSRF token and cross-origin state-changing requests are rejected; valid same-origin requests succeed.
- Untrusted, absent, and `null` Origin are rejected; credentialed wildcard CORS is impossible by configuration.
- Anonymous, disabled, revoked, wrong-role, and cross-venue requests are denied; venue scope cannot be overridden by request parameters.
- Login throttling and request-size limits are deterministic and tested with a controllable clock.
- No secret values appear in fixtures, snapshots, exception messages, or logs.

## Release boundary

This document is a design gate, not evidence that the controls above exist. Keep the application local/offline. Do not expose a FastAPI/other Python HTTP service, connect production data, or deploy until an actual adapter implements the controls and its focused tests pass. No account creation, paid service, external communication, or spending is required.

## Next dependency

First identify and select the Python HTTP framework only after inspecting the current Python dependency manifest and application entry point. Then implement the session store and cookie lifecycle as a separately tested module before wiring any operational or menu endpoint. Keep React as a static client and never move authentication authority into it.
