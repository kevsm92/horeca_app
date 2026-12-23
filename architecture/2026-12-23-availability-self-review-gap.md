# 2026-12-23 05:00 — Availability review self-review enforcement gap

## Scope

One focused implementation-readiness milestone: compare the current availability-request transition store with the previously approved manager-review security contract. No unrelated roster, shift-swap, payroll, or attendance behavior is changed.

## Verified source state

- Inspected `backend/availability_request_store.py` at develop blob `be64d6b42684e3cf59283372540c4dde355d31e8`.
- Inspected `backend/test_availability_request_store.py` at blob `0f93da65522712d1fe924c238293a3b22b9d095f`.
- Inspected `architecture/2026-12-18-manager-availability-review-transaction.md` at blob `c0b6f6f19d36cd6001e46a55e6e8fac438f03a9a`.
- Latest pre-change develop head: `63ed8625a04542a098583b5ad98919343cd57bd0`.

## Concrete gap

The store's `transition_request` accepts `accepted` and `declined` events when the caller supplies any non-empty `actor_id`. It validates request venue/staff scope and atomically updates status/revision with an audit event, but does not compare the reviewer actor to the request owner. Existing tests cover event replay, stale revisions, venue mismatch and rollback, but do not cover a reviewer attempting to decide their own request.

The 18 December contract explicitly requires default-deny self-review for manager decisions and a venue-scoped `staff.availability.review` capability. The store is a persistence boundary and must not be mistaken for the complete authorization layer: capability and active-membership checks still belong in the authenticated service layer, with the principal derived server-side.

## Next implementation increment

Add a fail-closed persistence guard for manager terminal decisions:
- for `accepted` or `declined`, reject when `event.actor_id == event.staff_id`;
- keep `withdrawn` semantics separate, because the employee is expected to withdraw their own request;
- add focused tests proving self-review rejection leaves request status, revision and audit rows unchanged, while employee withdrawal remains valid;
- retain venue scoping, expected-revision CAS, idempotent event replay and atomic audit append.

Before any API exposure, separately verify that the calling service enforces authenticated principal, `staff.availability.review` capability, active venue membership, and server-derived actor/venue IDs. A role label alone is insufficient.

## Verification and release status

This is a source-inspection and gap-recording increment only. No executable source or tests were changed. The available GitHub connector can read and write repository content but does not provide a local Python runtime; therefore no pytest result is claimed. Do not treat this note as proof the self-review vulnerability is fixed.

Synthetic data only. No public API exposure, notifications, payroll actions, external integrations, spending, or deployment. Main remains untouched.
