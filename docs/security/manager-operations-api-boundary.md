# Manager operations API boundary (design gate)

Status: specification only; no HTTP route is authorized or implemented by this document.
Date: 2026-12-03

## Scope

This boundary applies to manager reads and writes for the weekly roster and operational KPI dashboard. The existing operational KPI domain is described in the repository README as framework-neutral and non-public. Keep it that way until an authenticated Python HTTP application is independently verified.

## Trust boundary

1. Authenticate the request before loading any venue data. Reject absent, expired, revoked, or malformed sessions.
2. Resolve the active venue from the authenticated server-side principal/session. Never accept a client-supplied `venue_id`, tenant header, query parameter, or body field as authority.
3. Authorize the requested operation against a server-side role grant scoped to that resolved venue. A manager grant for venue A must not authorize venue B.
4. Pass the resolved venue identifier explicitly into every repository/domain query. Do not use global or ambient tenant state.
5. Keep secrets and session material out of logs, errors, URLs, frontend bundles, and persisted synthetic fixtures.
6. Return only the minimum fields needed by the manager view. Do not expose employee health details, payroll data, personal contact details, or raw authentication/audit secrets.

## Read contract requirements

- KPI values must carry a provenance state: `available`, `unavailable`, or `stale`; zero is a valid available value and must not stand in for missing source data.
- Include source/as-of timestamps and venue timezone where applicable. Distinguish scheduled shifts from explicit clock-in events; schedule alone never proves attendance.
- Do not aggregate sales as captured revenue unless a verified capture/settlement source exists. Order value and captured revenue are separate measures.
- A forbidden source remains forbidden; do not silently substitute synthetic values and label them live.
- Weekly roster reads are manager-authorized, venue-scoped, revisioned snapshots. Unknown/off/no-shift states must remain distinct.

## Write contract requirements (future roster workflow)

- Create, edit, and publish operations require manager authorization and an expected roster revision.
- Validate shift interval, venue timezone, staff membership, station membership, cross-midnight handling, and overlapping assignments on the server.
- Perform revision comparison and mutation atomically. A stale revision returns a conflict without partially applying changes.
- Record actor, venue, operation, timestamp, prior/new revision, and a minimal change summary in an append-only audit record.
- Notifications remain simulated; no external messages are sent.

## Minimum negative and concurrency test matrix

| Case | Expected outcome |
|---|---|
| No session / expired / revoked session | 401; no domain query |
| Authenticated non-manager | 403; no roster or KPI disclosure |
| Client supplies another venue ID | Ignore as authority or reject; server venue remains authoritative |
| Manager from venue A requests venue B | No cross-tenant rows or metadata |
| Repository query omits venue predicate | Test must fail; every query is scoped |
| Missing KPI source | Explicit unavailable state, not numeric zero |
| Scheduled worker without punch | Scheduled only; not counted as present |
| Two writes with same expected revision | At most one succeeds; other receives conflict |
| Invalid/overlapping shift | Validation error; no partial mutation |
| Audit persistence failure | Mutation rolls back; no unaudited write |

## Release gate

Do not expose a public backend or connect the React client to a write endpoint until the actual Python framework, session implementation, CSRF/origin policy, role-grant storage, venue resolution, query scoping, secret handling, and focused negative/concurrency tests have been inspected and verified. Keep all work offline with fictional records meanwhile. No payment, email, calendar, payroll, or supplier adapters are activated by this design.
