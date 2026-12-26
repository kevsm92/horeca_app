# Employee self-service: own-record access contract

Status: design increment; not an enabled endpoint. Synthetic data only.
Scope: read-only employee access to the authenticated worker's own roster and recorded time records. This does not implement login, punch capture, payroll, or manager access.

## Trust boundary

- Resolve the employee identity from the authenticated server-side session. Never accept a staff ID, venue ID, role, or tenant selector from query/body data as authority.
- Resolve the active venue membership on the server and require an active employee membership. A user belonging to multiple venues must select an authorized venue through a server-validated membership context; the requested venue is not trusted by itself.
- Query records using both the resolved venue ID and resolved employee ID in the database predicate. Do not fetch broadly and filter in application memory.
- Return only the caller's own records. Manager roster reads and privileged HR records remain separate authorization paths.
- Offboarded, suspended, expired-session, or missing-membership identities receive no employee data. Do not silently fall back to a demo identity.

## Proposed versioned read surface

The route names are illustrative until reconciled with the actual Python HTTP application:

- GET /api/v1/me/shifts?from=YYYY-MM-DD&to=YYYY-MM-DD
- GET /api/v1/me/time-records?from=YYYY-MM-DD&to=YYYY-MM-DD

Both responses carry a stable schema version, server-generated response timestamp, venue timezone identifier, and explicit data status. A successful empty result is distinct from unavailable data. Timestamps are ISO-8601 with offsets; preserve the original event instant and venue-local presentation context. Cross-midnight shifts retain their actual start/end instants rather than being split or inferred from display text.

Shift fields: shift ID, start/end instant, station/position label where authorized, and lifecycle state (draft/published/cancelled). Employee reads must not expose other workers' identities or manager-only notes.

Time-record fields: record ID, event type (clock-in, clock-out, break-start, break-end, correction), event instant, recorded timezone/offset, source (approved kiosk or manager correction), and review state. Do not expose diagnosis, absence reasons, pay rates, payroll calculations, disciplinary notes, device identifiers, or another employee's records. Corrections retain original provenance and identify that a manager-reviewed correction occurred without exposing confidential reviewer notes.

## Response and failure semantics

- 200 with `status: "available"` and records (possibly empty).
- 401 for missing/invalid authentication; 403 for authenticated but inactive/non-employee membership; 404 only where the API's established policy deliberately conceals resource existence.
- 400 for invalid date range; cap range length server-side.
- 503 / explicit unavailable status when the source is unavailable. Never translate unavailable into an empty array or zero hours.
- Use stable error codes and a request correlation ID; do not return SQL, stack traces, session material, or secrets.

## Privacy and employee rights

Provide an employee-visible correction/appeal workflow as a separate write capability with manager review and immutable audit provenance; this read contract does not permit employee mutation of source time events. Retention and access logging must be purpose-limited and venue-configured under reviewed Belgian employment/GDPR requirements. No automated penalties, wage deductions, employee scoring, or continuous location/activity monitoring.

## Minimum acceptance tests before implementation

1. Employee A cannot read employee B's shifts or time records, including by changing path/query identifiers.
2. Venue A membership cannot read venue B data; venue resolution comes from the authenticated membership context.
3. Unauthenticated, revoked-session, suspended, and offboarded identities are denied.
4. Empty and unavailable data are distinguishable; unavailable never becomes zero/empty.
5. Cross-midnight and daylight-saving transitions preserve correct instants and venue timezone.
6. Response schema excludes pay, diagnosis, private HR notes, and unrelated staff fields.
7. Date-range bounds and malformed dates are rejected; reads are deterministic and non-mutating.

## Dependency and implementation gate

Before adding routes, inspect the current develop tree for the Python HTTP framework, session middleware, membership/RBAC model, staff/shift/time-record schema, and test harness. Reuse those components. If any trust-boundary component is absent, keep this contract offline and do not expose an unauthenticated route. No React UI change is included; the separate frontend workstream owns presentation.

