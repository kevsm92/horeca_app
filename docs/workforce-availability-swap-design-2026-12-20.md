# Workforce feature increment — availability and shift-swap requests

**Date:** 2026-12-20  
**Status:** design increment only; no runtime behavior changed.

## Scope

Define the next small workforce feature after the verified roster and operational-statistics foundations: employee-submitted availability windows and shift-swap requests. This is a request workflow, not an automatic roster mutation. It uses fictional fixtures only until authenticated employee identity, venue RBAC and audit persistence are verified.

## Records

- `AvailabilityWindow`: stable ID, venue ID, staff ID, start/end instants, IANA venue timezone used for display, preference (`available` or `unavailable`), optional short reason, created-at, status and revision.
- `ShiftSwapRequest`: stable ID, venue ID, source shift ID and revision, requester staff ID, optional target staff ID, requested action (`offer` or `direct_swap`), status, created-at, resolved-at and resolving manager ID.
- `RequestDecision`: request ID, decision (`accepted` or `declined`), actor ID, timestamp, reason code and request revision.

Do not store health diagnoses or infer reasons from absence/availability. Keep optional reasons out of manager-facing views unless a separately authorized, justified field is later approved.

## State transitions

Availability: `submitted -> acknowledged` or `submitted -> withdrawn`. A manager may acknowledge receipt but cannot silently rewrite the employee's submitted interval; corrections are a new revision with provenance.

Swap: `submitted -> manager_review -> accepted | declined | withdrawn`. A direct swap requires explicit consent from both affected employees before manager approval. An offer may be accepted by an eligible colleague, but remains pending manager approval. Expired or stale requests are closed as `expired`, never silently accepted.

## Invariants and authorization

1. Every record is scoped to a venue resolved from the authenticated server-side principal; ignore client-supplied venue IDs for authorization.
2. Employees may create, read and withdraw only their own requests. A proposed recipient may read only the offer addressed to them. Managers with an explicit roster-management grant may review requests for their venue.
3. Accepting a swap is a single transaction: verify both employee consents, both current shift revisions, venue membership, role/station eligibility, overlap rules, rest/working-time policy hooks and roster revision; then update both assignments and append the decision/audit events atomically.
4. Any changed shift revision invalidates a pending approval. Return a conflict and require a fresh request; do not overwrite concurrent edits.
5. Reject cross-venue shifts, self-swaps, duplicate active requests for the same shift/revision, invalid or zero-length intervals, naive timestamps and intervals whose end is not after start. Support cross-midnight shifts using timezone-aware instants.
6. Availability is advisory input to a human roster decision, not a promise of work or an automatic denial/penalty. Never use it to score, discipline or reduce wages.
7. Record actor, timestamp, prior/new revision and decision provenance. Corrections remain append-only; define retention and employee access before production use.

## API slice proposed

Under the existing authenticated Python application (do not create a second server):

- `GET /api/v1/me/availability`
- `POST /api/v1/me/availability`
- `POST /api/v1/me/availability/{id}/withdraw`
- `GET /api/v1/manager/shift-requests?week=YYYY-MM-DD`
- `POST /api/v1/shift-requests`
- `POST /api/v1/shift-requests/{id}/decision`

All writes require an expected revision or idempotency key and return the new revision. The API must derive the venue from the session and enforce per-action RBAC. Do not expose these routes until session security, CSRF/origin defenses, tenant isolation and authorization tests exist.

## Minimum focused tests before implementation is considered complete

- Employee A cannot read, withdraw or decide Employee B's request.
- A manager from venue B cannot enumerate or decide venue A requests.
- A client-supplied venue ID cannot change the server-resolved scope.
- Missing consent, stale shift revision, overlap, ineligible station and concurrent decision each fail without partial roster mutation.
- Duplicate submission is idempotent; withdrawal and decisions are auditable.
- Cross-midnight and daylight-saving transitions preserve intended instants and venue-local display.
- Availability never changes a published shift or triggers a disciplinary/pay action.

## Dependencies and next step

Inspect the current Python HTTP/session and roster persistence implementation before adding models. The currently verified repository material includes a framework-neutral `horeca_ops.OperationalStats` module and tests; README explicitly says the KPI slice has no public HTTP endpoint and authentication/RBAC/venue resolution remain gated. Roster runtime files were not confirmed in this inspection. Therefore this increment deliberately stops at the contract and invariants rather than introducing an unintegrated, untestable persistence layer.

No external communications, payroll submissions, mobile punches, real staff data, paid services or deployment are involved.
