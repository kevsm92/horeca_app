# Employee self-service access contract (2026-12-18)

Status: design-only increment. The connector can enumerate branch names and inspect a known roster commit, but repository contents could not be retrieved (README.md returned GitHub 404) and the current develop commit SHA could not be established. No Python endpoint or authorization code is claimed as changed or tested.

## Scope
Define the minimum authorization boundary for a future employee self-service read endpoint. This is one bounded workforce-foundation increment; it does not implement login, punches, payroll, or manager roster editing.

## Identity and authorization invariants
- Resolve the authenticated principal from the server-validated session. Never accept an employee ID, venue ID, role, or permission supplied by the request as proof of identity.
- Resolve employee-to-venue membership from trusted server-side records for every request. Reject absent, inactive, or ambiguous membership; never fall back to a demo employee.
- An employee may read only their own explicitly allow-listed profile and own published shifts, approved/visible time records, and break records. Exclude other employees, manager notes, HR-only attributes, absence reasons, diagnosis, pay rates, and payroll exports.
- Manager access is a separate permission path and must not be inferred from employee membership. Require explicit venue-scoped roster permission.
- Offboarding or session revocation must make subsequent requests fail closed. Cached responses must not survive membership or session revocation.
- Every lookup must include the server-resolved venue and employee scope. Never perform a global employee lookup followed by application-level filtering.

## Proposed read contract
GET /api/v1/me/work-schedule?from=YYYY-MM-DD&to=YYYY-MM-DD

Return only published shifts belonging to the authenticated employee and resolved venue. Each item contains a stable shift ID, authorized station label, venue-local start/end timestamps with IANA timezone, and publication revision. Cross-midnight shifts retain their actual end date. Validate a bounded date range and reject malformed or inverted ranges.

GET /api/v1/me/time-records?from=YYYY-MM-DD&to=YYYY-MM-DD

Return only the caller's own factual punch and break events, with UTC instant, venue timezone, event kind, and correction provenance/status. A missing event remains missing; never synthesize a punch from a scheduled shift. Pending corrections remain visibly pending and never silently replace the original event.

## Privacy and operational constraints
- Absence data is out of scope. Later absence support stores only necessary status/date data and keeps privileged HR details separate.
- No mobile punch capability is introduced; attendance capture remains kiosk-only.
- No continuous location, camera, biometric, productivity, or behavioural monitoring.
- No penalties, wage deductions, or employee scores. Corrections require a transparent employee request and authorized human review with an auditable decision.
- Use fictional fixtures only until authentication, RBAC, tenant isolation, and privacy review are verified.

## Required focused tests before implementation can be exposed
1. Unauthenticated request is rejected.
2. Employee A cannot read employee B by changing path, query, header, or body identifiers.
3. Venue A membership cannot read venue B records, including colliding IDs.
4. Inactive/offboarded membership and revoked session are rejected.
5. Employee response schema excludes manager-only and HR-sensitive fields.
6. Scheduled shifts never appear as actual punch events.
7. Cross-midnight and timezone boundary records preserve instants and venue-local representation.
8. Correction reads preserve the original event and expose pending/approved state without backdating.
9. Range limits and invalid dates are rejected without broad database scans.

## Dependencies and exit criteria
Before coding, inspect the actual develop tree and Python framework; locate session principal resolution, venue membership, role grants, staff/shift/time models, migrations, and test harness. Reuse those boundaries rather than introducing a second auth system. Implement one endpoint at a time with the focused tests above. Do not expose a public backend or connect real staff data until API security gates are independently verified.

## Run evidence and limitation
Known prior work inspected: issue #4 describes a fictional browser-only weekly roster and leaves authenticated Python roster API integration pending; commit 05db6f6bb4d228eb064693e6c94a785779acd87e adds that frontend demo and four unit tests. That commit is not evidence of the current develop head. Repository content fetch for README.md on develop returned 404, so implementation, test execution, secret scanning, and current-head verification were not possible in this run.

No credentials, real employee records, external services, or paid dependencies are specified or used.