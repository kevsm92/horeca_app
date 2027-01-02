# 2026-12-29 — Shift-swap offer expiry contract

## Scope

Define one missing lifecycle boundary: expiry of an employee shift-swap offer that is still awaiting a recipient response or manager review. This is a design-only increment. It does not add a scheduler, HTTP route, notifications, or roster mutation.

## Verified baseline

The current develop source contains employee offer/response/retraction, manager review, and transactional roster application modules. The apply adapter rejects applications at or after the offered shift's start instant. The existing apply tests cover exact-start rejection, after-start rejection, equivalent instants across offsets, a Brussels spring DST transition, and rollback of roster/offer/audit state.

The current offer payload has no expiry deadline or explicit expiry transition. shift_swap_offers stores the current status and JSON payload, while shift_swap_events is append-only. The current head's Python Actions run (run 1141, commit 49a7654342e7c2cb68f56797a11f9b59af0419b8) completed with conclusion FAILURE; this design must not be treated as tested implementation.

## Policy contract

1. A venue may configure a maximum response/review window. The policy must be explicit, versioned and server-controlled; do not hardcode a universal duration.
2. At offer creation, the trusted application boundary computes and persists an absolute expires_at_utc deadline from a trusted server clock and the active venue policy revision. Store the policy revision and the UTC deadline in the immutable offer-creation event.
3. Expiry is an explicit terminal transition available only from pending_recipient or pending_manager. The command receives a trusted server timestamp, validates it is timezone-aware, and compares normalized instants. At exact deadline (now >= expires_at) the offer is expired.
4. The expiry command must run under SQLite BEGIN IMMEDIATE, re-read the canonical venue/offer row, and compare the expected current status and captured roster revision. It appends exactly one offer_expired event and changes the offer state in the same transaction. Replays return a stable already-expired outcome or a conflict; they must never append a second event.
5. Manager review, sender withdrawal and recipient retraction must reject an offer whose persisted deadline has passed, even if an expiry worker has not yet run. A rejected action must not mutate the roster or append its success event. The expiry transition itself remains a separate explicit command.
6. Once manager approval is persisted, expiry does not silently revoke that approval. Application remains governed by the existing roster revision, overlap, persisted approval, and shift-start temporal guards. If a business wants approval to lapse too, that is a separate explicit manager-review policy, not implicit offer expiry.
7. Legacy offers without a deadline remain non-expiring until explicitly migrated or reviewed. Never infer a deadline from the current date or retroactively expire historical offers.
8. No employee is penalized, charged, or marked absent because an offer expired. No email, SMS, push or other external message is sent. The UI may display the deadline and terminal status once a safe authenticated read boundary exists.

## Required invariants and focused tests

- Reject naive timestamps, malformed deadlines, non-positive configured windows, and invalid policy revisions.
- UTC and offset-equivalent timestamps yield the same expiry decision; include a DST-fold fixture.
- Before deadline: expiry is rejected and offer/event rows remain byte-for-byte unchanged.
- At and after deadline: exactly one expiry event is appended and status becomes expired.
- Concurrent expiry attempts yield one terminal event; replay cannot duplicate it.
- Expired offers cannot be accepted, retracted, withdrawn, reviewed, or applied.
- A different venue cannot discover or expire the offer; venue identity is derived from the authenticated manager/service principal.
- A stale expected revision or changed status causes a conflict with no writes.
- Approval committed before the expiry transition remains reviewable/applicable under the existing approval and shift-start rules.
- Append-only event triggers continue to reject update/delete.

## Implementation order / dependencies

1. Add a venue-scoped, versioned expiry-policy value with a bounded positive duration and manager-authorized configuration.
2. Add expires_at_utc and policy revision to newly created offer payloads and creation events; do not change legacy rows.
3. Add a pure temporal predicate and focused unit tests.
4. Add a transactional expiry adapter and append-only event type, with idempotent race tests.
5. Enforce deadline checks in recipient response and manager review transactions; add cross-venue and stale-revision negative tests.
6. Add a bounded offline worker/manager action only after transaction tests pass. Do not expose a public route until authentication, CSRF/origin protection, venue authorization and audit boundaries are verified.

## Verification and release boundary

This document is an architecture contract, not implementation evidence. No Python tests were run in this session. The latest known CI run is failing, so code changes depending on that suite must wait for the failure to be diagnosed and the focused tests to pass. Keep all records synthetic, offline and within the €0 constraint.