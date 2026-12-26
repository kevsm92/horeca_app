# HORECA API release security gates

**Status:** design gate; not evidence that the current application passes it.  
**Scope:** authenticated Python HTTP API, including manager roster/statistics and menu catalog reads.  
**Data:** synthetic fixtures only. No public deployment is authorized by this document.

## Required request boundary

1. Resolve the authenticated principal from a server-validated session. Never accept a venue identifier as proof of membership.
2. Resolve the active venue from server-side membership and role grants for every request.
3. Authorize the specific operation (for example, manager roster read/write) after authentication and venue resolution.
4. Open storage through a trusted repository boundary whose every query is constrained by the resolved venue. Do not rely on client-side filtering.
5. Validate request schemas and bound pagination, date ranges, payload sizes and query complexity.
6. Return explicit unavailable/not-configured states for absent operational sources; never substitute fabricated zeroes or label synthetic values as live.

## Session and browser protections

- Use HTTPS-only, HttpOnly, appropriately SameSite session cookies; set Secure outside local development.
- Rotate session identifiers at login and privilege changes; revoke on logout, account disablement and session expiry.
- For cookie-authenticated state-changing requests, require a server-validated CSRF token and validate Origin against an explicit allowlist. Reject missing or mismatched origins where browser-origin validation is required.
- Do not enable permissive credentialed CORS. Keep allowed origins explicit.
- Apply bounded login and sensitive-operation throttling without exposing whether an account exists.
- Keep secrets out of source, logs, fixtures and error responses.

## Manager roster write invariants

- Require manager-authorized venue membership for create, edit and publish.
- Require an expected server revision on mutation; reject stale revisions with a conflict response and the current revision, without silently overwriting.
- Perform overlap checks and revision comparison in one database transaction. Enforce venue-scoped uniqueness/constraints in storage where possible.
- Treat scheduled shifts and actual attendance as separate records. A scheduled shift never implies clocked-in presence.
- Record actor, venue, operation, timestamp and before/after revision in an append-only audit event. Do not store sensitive absence diagnoses.
- Publish is an explicit state transition; it must not send notifications or contact staff in this offline prototype.

## Operational-statistics integrity

- Every metric declares source, aggregation window, venue timezone, last successful source timestamp and freshness state.
- Distinguish available, stale, unavailable, forbidden, mock and explicit numeric zero.
- Keep order value distinct from captured revenue. Do not report revenue unless a verified source supports it.
- Count actual clock-in events for presence; scheduled headcount is a separate metric.
- Do not claim real-time/live status when backed by fixtures or stale data.

## Minimum negative-test matrix before exposing any endpoint

| Test | Required outcome |
|---|---|
| No session / expired / revoked session | 401; no protected data |
| Authenticated non-manager writes roster | 403; no mutation |
| Venue A principal requests Venue B data | no cross-venue disclosure or mutation |
| Client supplies another venue ID | ignored or rejected; server context remains authoritative |
| Missing/invalid CSRF token on cookie-authenticated mutation | rejected; no mutation |
| Missing or untrusted Origin | rejected for browser mutation |
| Stale expected roster revision | 409; no lost update |
| Concurrent overlapping shift writes | at most one conflicting write commits |
| Scheduled shift without clock-in | not counted as present |
| Missing KPI source | unavailable, not zero |
| Synthetic/mock source | explicitly labeled mock, never live |

## Release decision

Do not expose a public FastAPI/Python backend until the repository's actual route inventory, authentication/session implementation, CSRF/origin controls, role authorization, venue-scoped queries, secret handling and the negative tests above have been inspected and verified. A README statement or this checklist is not proof of implementation. Keep the system local/offline until all gates pass. Do not deploy merely because a hosting tier advertises a free allowance; require verified non-metered operation, no payment card requirement and no credible surprise-billing path.

## Verification record for this increment

This is a security acceptance specification only. The repository source files and executable test harness were not available to inspect through the current GitHub file reads in this run; therefore no application tests, endpoint behavior or deployment gates are claimed as passing. Next implementation dependency: recover and inspect the Python API, session/auth middleware, storage repositories and test layout, then implement the first failing negative tests before enabling any route.
