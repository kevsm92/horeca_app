# Shift-swap trusted clock provenance contract — 2026-12-29

## Scope

Define the next safe integration boundary for the existing offline SQLite shift-swap review/application path. This is a documentation-only increment. It does not add an HTTP route, accept employee punches, send notifications, or change roster state.

## Verified source state

The inspected `develop` head is `0a8e50f4da7581c54cc745d1ab6b80f46b807a5f` (2026-12-29 09:03:03 UTC). The atomic application adapter `backend/employee_shift_swap_apply_store.py` already rejects `applied_at >= shift_start` inside `BEGIN IMMEDIATE`, before writing the append-only roster-change event. Its focused tests cover equality, after-start rejection, offset equivalence, rollback, and a Brussels spring DST transition.

The adapter still receives `applied_at` as a caller argument. Its docstring requires a trusted authenticated manager principal, but the inspected module deliberately has no HTTP listener or request/session integration. Therefore the temporal guard is correct only when its caller supplies a server-derived timestamp; a browser-supplied timestamp must not be trusted.

## Required clock boundary

When an authenticated application boundary is later introduced:

1. Resolve the manager principal from the server-side authenticated session. Derive venue, actor, role and capability from that principal, never request fields.
2. Generate `applied_at` on the server immediately before invoking `apply_approved_offer`, using an aware UTC instant (for example, `datetime.now(timezone.utc)`).
3. Do not accept `applied_at`, `now`, or equivalent time values from query parameters, JSON bodies, headers, local storage, or client clocks.
4. Keep the existing domain argument for deterministic offline tests. The production boundary, not the domain adapter, owns timestamp provenance.
5. Capture one instant per application attempt and pass that exact value through the transaction and audit payload; do not generate separate times for validation and event recording.
6. On clock-provider failure, fail closed before mutation. Do not substitute a client timestamp, zero, cached value, or guessed time.
7. Preserve the existing strict temporal rule: normalize aware instants and require `applied_at < shift_start`; equality is already started.
8. Keep this operation offline/local until session, CSRF/origin, venue isolation, authorization, secret hygiene and relevant integration tests are independently verified. No public backend exposure is authorized by this contract.

## Focused acceptance tests for the future boundary

- A valid authenticated manager request receives a server-generated aware UTC timestamp; the request body cannot override it.
- A malicious `applied_at` field, query parameter, or header is ignored or rejected and never reaches the domain adapter as the clock source.
- A clock-provider exception returns a generic unavailable response and leaves offer, roster snapshot and append-only event ledger unchanged.
- The same captured instant is passed to the domain adapter and recorded in the event.
- Unauthenticated, wrong-role, missing-capability and cross-venue requests cannot reach the mutation adapter.
- Existing domain temporal, DST, rollback, duplicate-event and stale-revision tests remain required.

## Verification and release status

This increment adds no executable code, so it has no new local test result. The latest inspected Python Actions run for the exact `develop` head (`52487180717`, job `162376010169`) completed with **failure** at “Run repository Python tests”; setup, checkout, Python setup and test-runner installation succeeded. The failure detail was not available through the accessible job summary in this run. Do not infer which tests failed.

The branch is not deployment-ready. No external service, payment provider, guest/staff data, or paid resource is used.