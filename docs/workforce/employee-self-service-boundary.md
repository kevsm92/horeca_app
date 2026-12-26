# Staff self-service identity boundary (architecture increment)

Status: design-only; no staff login or HTTP route is enabled by this document.

## Scope

Define the minimum authorization boundary for a future employee self-service read of that employee's own venue-scoped profile and published shifts. This is a prerequisite, not a claim that the repository currently has an authenticated Python HTTP application.

## Trust and identity rules

- Resolve the authenticated principal from a server-validated session. Never accept an employee ID, venue ID, role, or permissions from request JSON, query parameters, or client state as authority.
- Resolve the active venue from the server-side membership associated with that principal. A venue switch must be an explicit, separately authorized session operation.
- Map the principal to exactly one active staff membership for the requested venue. Reject missing, disabled, ambiguous, or revoked mappings; fail closed.
- For employee self-service, derive the staff record from that mapping. Do not expose an endpoint that accepts an arbitrary staff ID for self-service reads.
- Manager roster access is a separate permission (staff.roster.read) and must not be inherited by ordinary employee access. HR-sensitive records (absence details, contract rates, payroll data, corrections) require distinct narrowly scoped permissions and are out of this increment.

## Minimal future contract

GET /api/v1/me/shifts?from=<ISO-8601>&to=<ISO-8601>

- Authentication: required; no anonymous fallback.
- Authorization: active staff membership in server-derived venue.
- Subject: only shifts assigned to the mapped staff member; no caller-supplied subject identifier.
- Data: shift ID, start/end timestamps with offset, venue-local timezone identifier, station label if authorized, and publication state. Do not return colleague lists, HR notes, absence reasons, pay rates, or manager-only fields.
- Time range: bounded maximum window; validate ISO-8601 offsets and reject inverted or excessive ranges.
- Response semantics: distinguish an empty list from authentication/authorization failure; never substitute demo or fabricated live records.
- Caching: private/no-store until a reviewed cache policy exists.

## Lifecycle and privacy invariants

- Offboarding/revocation invalidates access on the next authorization check; do not rely solely on a long-lived client token.
- Employee access is read-only. Corrections and disputes must be a separate auditable workflow with manager review; no automatic wage deductions, penalties, or disciplinary outcomes.
- Store only operational facts required for shifts and access. Absence status/dates, if later added, must not include diagnosis in this employee-facing contract.
- Log security-relevant access decisions with actor, venue, action, timestamp and outcome; do not log session secrets or unnecessary response payloads.

## Required tests before implementation can be exposed

1. Unauthenticated request is rejected.
2. Employee A cannot read employee B's shifts, including by adding an ID parameter.
3. A principal with membership in venue A cannot read venue B data by changing headers, path, query, or body.
4. Disabled membership and revoked session are rejected.
5. Employee role cannot access manager roster or HR endpoints.
6. Empty schedule returns an explicit empty collection, not fabricated shifts.
7. Offset-aware boundaries, inverted ranges, and maximum-window enforcement are tested.
8. Offboarding takes effect without waiting for token expiry.

## Dependencies / release gate

The current verified repository material available to this run documents a framework-neutral operational KPI slice and explicitly says no public HTTP endpoint exists; authentication, RBAC, venue resolution, and live adapters remain gated. Therefore this contract must not be treated as an implemented route. Before coding it, inspect and recover the actual Python source, identify its persistence/session model, and add tests at the domain/service boundary first. Do not add a public endpoint or connect real employee data until authentication, CSRF, venue isolation, authorization, secret hygiene, and focused negative tests pass.

No external services, accounts, credentials, camera feeds, payroll submissions, or spending are involved. All future fixtures must be synthetic.
