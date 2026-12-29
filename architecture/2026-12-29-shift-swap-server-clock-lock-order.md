# Shift-swap apply clock sampling — 2026-12-29

## Scope

One follow-up correctness increment for the offline SQLite shift-swap apply path. The existing temporal guard compares the offered shift start with an aware UTC-normalized `applied_at`, and the server-clock wrapper avoids accepting a browser timestamp. This note isolates a remaining clock-provenance race; it does not change roster data or expose an HTTP route.

## Verified source observation

At the inspected `develop` source, `apply_approved_offer_from_server_clock()` calls its clock function before delegating to `apply_approved_offer()`. The latter acquires `BEGIN IMMEDIATE` only after input validation. If another SQLite writer holds the lock, the operation may wait after the timestamp has already been sampled. A shift could begin during that wait, while the stale pre-lock timestamp still passes the existing `applied_at < shift_start` rule.

The lower-level `apply_approved_offer()` also remains callable with a caller-provided timestamp. It is therefore an internal trusted-domain primitive, not a suitable future HTTP/controller entry point.

## Required next implementation

1. Make the supported application entry point acquire `BEGIN IMMEDIATE` before sampling the production clock.
2. Sample one timezone-aware instant from the server clock immediately after the write lock is acquired; use that same instant for the shift-start decision and append-only audit event.
3. Keep the comparison normalized to UTC and reject equality as already started.
4. Ensure every rejection rolls back without changing the offer, roster revision/payload, or audit-event count.
5. Keep deterministic clock injection test-only. Do not accept client-supplied timestamps or permit a route/controller to call the lower-level primitive directly.
6. Avoid nested transactions: refactor the primitive to accept an already-open transaction or move the transaction boundary so exactly one `BEGIN IMMEDIATE` owns the whole operation.

## Focused acceptance tests

- A lock-contention test holds a competing write transaction, advances the injected server clock past shift start before releasing the lock, and verifies that apply is rejected.
- A pre-start timestamp succeeds; equality and post-start timestamps reject.
- UTC-equivalent offsets and a repeated Europe/Brussels autumn DST wall time compare by instant.
- On every rejection, persisted offer state, roster revision/payload, and append-only change count are byte-for-byte unchanged.
- The production-facing wrapper never accepts an explicit timestamp argument; the deterministic clock seam is not exposed through an HTTP request schema.
- Existing venue isolation, persisted manager approval, participant self-approval, duplicate-event, overlap and expected-revision checks remain intact.

## Boundaries

Synthetic venue, staff and shift identifiers only. No mobile punches, employee monitoring, notifications, payroll effects, or external integrations. This is an operational integrity rule, not a statement of Belgian employment-law requirements. No test execution or code change is claimed by this documentation-only increment.
