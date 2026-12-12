# Offline payment mock adapter contract — 2026-12-06

Status: architecture increment only. This document does not activate a provider, move money, or claim an implementation exists.

## Boundary

The adapter is deterministic and local. It accepts synthetic payment intents only and never performs network I/O. Production provider credentials, payment terminals, webhooks, settlement APIs and customer card data are out of scope. The €0 constraint is absolute.

## Intent lifecycle

Use an explicit state machine:

- `created`: validated bill allocation exists; no attempt has run.
- `pending_mock`: a simulated attempt has been recorded.
- `authorized_mock`: mock authorization outcome only; not a real authorization or captured funds.
- `captured_mock`: simulated capture only; not revenue or settlement evidence.
- `failed_mock`: deterministic simulated failure.
- `cancelled_mock`: cancelled before simulated capture.
- `refunded_mock`: simulated refund recorded against a prior simulated capture.

Never represent a mock state with an unqualified real-world state such as `paid`, `settled` or `refunded`. UI and exports must retain the mock qualifier.

## Money and allocation invariants

- Store all amounts as integer euro cents; reject floats, non-integers and negative amounts.
- Bill allocations must sum exactly to the bill amount. Tips are separate integer-cent allocations and must not silently alter the bill subtotal.
- A split is immutable once an attempt references it. Amendments create a new allocation revision.
- A simulated refund must reference one captured mock attempt, cannot exceed its remaining refundable amount, and is idempotent.
- Currency is fixed to EUR in this slice. No FX conversion is implied.

## Idempotency

Every create-attempt and refund command carries a caller-generated idempotency key scoped to the venue and operation. Persist the key, canonical request fingerprint and result atomically.

- Same key + same fingerprint: return the original result without another state transition.
- Same key + different fingerprint: reject as an idempotency conflict.
- Concurrent duplicate requests: exactly one transition wins; all callers receive the same persisted outcome.
- A failed transaction must leave neither a partial ledger entry nor a consumed key.

Do not use a process-local dictionary as the authoritative idempotency store.

## Minimal acceptance tests before implementation can be called complete

1. Integer-cent validation rejects float, string, negative and overflow inputs.
2. Split allocations reject under-allocation and over-allocation; exact allocation succeeds.
3. Tip is tracked separately and total arithmetic is explicit.
4. Replaying a create-attempt key returns the identical attempt ID and does not add a second attempt.
5. Reusing a key with a changed amount or bill revision returns conflict.
6. Two concurrent requests with the same key persist exactly one attempt.
7. Refund replay is idempotent; cumulative refunds cannot exceed captured mock amount.
8. Refund of failed, pending or cancelled attempts is rejected.
9. Cross-venue attempt/refund references are denied by server-derived venue scope.
10. Adapter tests prove zero outbound network calls and no provider SDK/credential dependency.
11. Receipts identify the transaction as a simulation and never imply funds were transferred.
12. Failure injection around persistence proves atomic rollback.

## Integration and safety gates

- Keep the adapter behind an application interface; domain code must not depend on a vendor SDK.
- Authenticate and authorize before loading venue-owned bills; derive venue identity from trusted server session context, never request payload.
- Do not expose a public endpoint until session, CSRF, authorization, tenant-isolation, secret-hygiene and negative tests pass.
- Do not log card data, credentials, or unnecessary personal data. This mock accepts no PAN, CVV or bank details.
- No live provider, webhook, settlement, refund, receipt email, deployment, external account or paid service is permitted by this milestone.

## Follow-up backlog

Implementation must begin only after inspecting the current develop tree and payment/domain abstractions. Add persistence and transactional concurrency tests first, then the deterministic adapter and receipt projection. Re-run the repository's focused test suite and secret/synthetic-data checks before claiming implementation complete.