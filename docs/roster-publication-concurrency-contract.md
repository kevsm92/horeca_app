# Weekly roster publication: revision and conflict contract

Status: design contract for the Python-side roster domain. This is not an implemented HTTP endpoint and must not be presented as one.

## Scope

Define the concurrency boundary for manager edits and publication of a venue's weekly roster. The frontend weekly grid is a fictional, read-only snapshot; the operational KPI slice is framework-neutral and explicitly has no public HTTP endpoint. This increment adds no route, authentication mechanism, or persistence implementation.

## Aggregate and revision

- Aggregate key: (server-resolved venue_id, ISO week_start_date), where week starts Monday in the venue's configured timezone.
- Each committed mutation increments one monotonically increasing integer revision for that aggregate.
- A read returns the revision with the roster snapshot. Clients treat the snapshot and revision as one indivisible version.
- Venue identity is derived from the authenticated server-side principal/session, never from a request body, query parameter, or client-supplied header.
- Staff and station references are resolved inside the same venue. A cross-venue reference is rejected without revealing whether the referenced object exists.

## Edit and publish preconditions

A manager mutation carries expected_revision. Within one database transaction:

1. Resolve and authorize the manager for the server-derived venue and roster-management permission.
2. Lock or perform a compare-and-swap update on the roster aggregate for (venue_id, week_start_date).
3. If the stored revision differs from expected_revision, abort with a conflict; return the current revision and require explicit reload/reconciliation. Never silently overwrite.
4. Validate all affected shifts before writing: valid staff/station membership, start before end after timezone-aware interpretation, explicit venue timezone, cross-midnight end date, no prohibited overlap for the same staff member, and any venue-configured rest/coverage rules.
5. Persist the mutation, append an audit event with actor, venue, aggregate key, previous/new revision, action and server timestamp, then increment revision atomically.
6. Commit. Any validation, audit-write or persistence failure rolls back the entire mutation.

Publishing uses the same compare-and-swap precondition and transaction. A successful publish creates an immutable published snapshot at the new revision; later edits create a new draft revision and do not rewrite the prior published snapshot. Notifications remain disabled/mocked.

## API error semantics (future authenticated API)

- 401: no valid authenticated session.
- 403: authenticated principal lacks roster-management permission.
- 404: roster aggregate absent within the authorized venue, without cross-tenant probing.
- 409: stale expected revision; no mutation occurred.
- 422: invalid shift, staff/station association, timezone or overlap.
- 503: storage unavailable; no partial mutation.
- Success responses include aggregate key, revision, state (draft/published), server timestamp and resulting representation.

Do not expose these routes until session security, CSRF/browser-origin protections, RBAC, venue isolation, secret hygiene and negative tests are implemented and verified.

## Focused acceptance tests required with implementation

1. Two managers read revision N; first update commits N+1; second update with N receives 409 and changes nothing.
2. Concurrent publication and edit cannot both commit from the same expected revision.
3. A failure writing the audit event rolls back the roster mutation and revision.
4. A staff or station ID from another venue is rejected; no data is disclosed.
5. A manager without roster permission cannot read or mutate the roster.
6. Cross-midnight shifts are stored with unambiguous local dates/timezone and UTC instants; overlap detection includes the next calendar day.
7. A published snapshot remains unchanged after subsequent draft edits.
8. Retry after a lost response must use the new revision; stale retries cannot duplicate or overwrite a mutation.

## Boundaries and next dependency

Use synthetic staff only. No mobile punches (kiosk-only attendance boundary), payroll data, employee scoring, automatic discipline, external notifications or public deployment. Next implementation dependency: inspect the actual Python source tree and existing storage/test conventions, then implement this aggregate transactionally in the established Python domain layer before adding an authenticated route.

## Idempotent publication command (increment 2026-12-28)

Optimistic revision checks prevent lost updates, but a client retry after a network timeout also needs a stable command identity. The publish command therefore carries an idempotency key generated once by the client and retained across retries. Scope its uniqueness to the authenticated actor, server-resolved venue, operation name and roster week.

The server canonicalizes the validated request payload and stores (scope, key, payload digest, terminal response) in the same transaction as the roster mutation, revision increment, immutable published snapshot and audit event. Enforce a unique constraint on (venue_id, actor_id, operation, week_start, idempotency_key).

- Same key + same canonical payload: return the original status/body and resulting revision; do not write another snapshot, increment the revision, or append another audit event.
- Same key + different canonical payload: return 409 idempotency_key_reused; do not mutate any roster state.
- First request with stale expected_revision: return 409 revision_conflict and do not reserve the key as a successful publication. A corrected command must use the newly reviewed revision and a new key.
- Validation or storage failure: roll back the roster mutation and idempotency record together. Never persist a success response without the corresponding committed roster state.

The canonical payload must include the expected revision and normalized shift changes, but exclude transport-only fields. Store only the minimum response needed for deterministic replay; apply a documented retention window and ensure keys cannot be replayed across venues or actors. Do not expose idempotency records to staff users or unrelated venue managers.

Additional focused tests: (1) concurrent duplicate requests with the same key produce one revision and one audit event; (2) a replay after simulated response loss returns the same publication result; (3) same key with changed shifts is rejected; (4) identical key in a different venue is an independent scope; (5) transaction rollback leaves neither a roster change nor a successful idempotency record. These tests are required before implementation is considered complete.
