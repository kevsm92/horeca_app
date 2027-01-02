# Weekly roster publication: revision-guard contract

**Status:** design increment; not an implemented or exposed API.  
**Scope:** one concurrency boundary for manager roster edits and publication.  
**Data policy:** fictional staff and shifts only; no notifications or payroll effects.

## Contract

A roster is a venue-owned aggregate identified by an opaque roster ID and a server-maintained monotonically increasing integer `revision`. Every read returns the revision as an opaque concurrency token (for example, an ETag). Every mutation must carry the revision observed by the manager.

The server resolves the authenticated principal and venue from the trusted session. A client-supplied venue ID is never an authorization input. Before applying a mutation, the server must verify, in this order:

1. authenticated session is valid and not revoked;
2. principal has the manager/owner permission for roster editing in the server-resolved venue;
3. roster belongs to that venue;
4. supplied expected revision equals the current revision;
5. the proposed shift set passes domain validation;
6. update and revision increment commit atomically.

A stale revision returns a conflict (HTTP 409) with no partial writes. A missing or malformed revision is rejected (HTTP 428 or 400, consistently documented). A caller outside the venue receives a non-disclosing not-found/forbidden response according to the API's established policy. Unauthorized requests must not reveal roster contents or current revision.

## Domain validation at the same transaction boundary

- Shift start and end are timezone-aware instants; end must be after start. Cross-midnight shifts are represented by distinct instants, not inferred from clock strings.
- Staff and station references must belong to the same venue.
- Reject duplicate/overlapping assignments for the same staff member unless an explicitly modelled compatible split assignment permits them.
- Validate station eligibility/role grants where the domain has verified data; do not infer qualifications.
- Publication changes only roster publication state and revision. It does not create clock punches, assert attendance, calculate wages, or send messages.
- Scheduled status and actual kiosk clock-in status remain separate facts.

## Atomic mutation outline

Within one database transaction, perform a conditional update equivalent to:

```sql
UPDATE rosters
SET revision = revision + 1, updated_at = :now
WHERE id = :roster_id
  AND venue_id = :session_venue_id
  AND revision = :expected_revision;
```

Require exactly one affected row before writing associated shift changes and audit provenance. If the affected-row count is zero, roll back and return conflict or the non-disclosing access response. The implementation must use the repository's actual database abstraction and transaction mechanism; this SQL is illustrative, not a migration instruction.

Audit entries record actor ID, venue ID, action, prior/new revision, server timestamp and changed record identifiers. Do not copy sensitive HR fields into general operational logs.

## Focused acceptance tests required before implementation is exposed

1. Two managers read revision N; first update succeeds and advances to N+1; second update using N conflicts and writes nothing.
2. A transaction failure midway leaves both shifts and revision unchanged.
3. A manager from venue B cannot read or mutate venue A's roster, even with a guessed roster ID and valid revision.
4. A non-manager in the same venue cannot mutate or publish.
5. Missing, malformed and stale revision tokens are rejected deterministically.
6. Cross-midnight shifts validate as instants; invalid end-before-start shifts are rejected.
7. A scheduled shift never appears as an actual clock-in/presence event.
8. Publication produces no guest/staff communication, payment, payroll, or attendance side effect.

## Dependencies and release gates

- Locate and reuse the verified Python HTTP framework, session middleware, venue resolver, RBAC policy, database transaction layer and audit mechanism before coding.
- Add the conditional revision check to the existing roster aggregate rather than introducing a second roster store.
- Run the focused tests above plus the existing Python suite and secret/synthetic-data checks.
- Do not expose a public endpoint or deploy until authentication, CSRF, venue isolation, authorization, secret hygiene and relevant tests are verified.
- Keep the React SPA as a client of the versioned Python contract; do not add a Node server.
- No mobile punches, real staff records, real notifications, paid dependencies or external service calls.

## Backlog status

This document specifies one missing concurrency contract only. It does not claim that roster persistence, authentication, RBAC, API routes, tests, or publication are implemented. The accessible repository README describes an operational KPI slice as framework-neutral and explicitly release-gated; the latest commit visible through the connected repository view is the 10 November 2026 initialization commit. The referenced earlier roster increment could not be independently located in the accessible `develop` view during this run. Reconcile this contract against the actual source before implementing it.
