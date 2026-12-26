# 2026-12-06 — Payment integration QA finding: refund retry semantics

## Scope

Focused integration-QA review of the offline-only payment simulator at the verified `develop` head. This is a static source review, not a claim that the full suite was executed.

## Verified baseline

- `payment_mock.py` authorizes with an idempotency key and rejects reuse with a different request fingerprint.
- Capture is a one-way transition from `authorized` to `captured`.
- Refund accepts positive integer cents and rejects amounts exceeding the original amount.
- Ownership is checked against the supplied venue identifier.
- Existing `test_payment_mock.py` covers authorization replay, payload conflict, partial/full refunds, over-refund, cross-venue access and invalid transitions.

## QA finding — refund operation is not idempotent

The refund method has no operation-level idempotency key or refund ledger. Replaying the same refund request after a timeout is indistinguishable from a second intentional refund. If the remaining refundable balance permits it, the replay increments `refunded_cents` again. The aggregate cap prevents over-refunding the payment, but it does not prevent duplicate partial refunds that remain under the cap.

Example: a captured €20.00 payment receives a €5.00 refund; a retry of the same logical request can apply another €5.00, leaving €10.00 refundable. This is an incorrect duplicate side effect even though the total remains below the cap.

## Required bounded follow-up

1. Add a refund-operation idempotency key, scoped to the venue and payment.
2. Persist an immutable refund operation record (or equivalent in-memory record for this simulator) containing the request fingerprint and resulting payment snapshot.
3. Exact replay returns the original result without changing the balance; same key with a different payment or amount is rejected.
4. Distinct keys represent distinct intentional partial refunds, still bounded by the captured amount.
5. Keep the payment-level venue ownership check and synchronize lookup, fingerprint validation, balance check and mutation under the same lock/transaction.
6. Add tests for exact replay, conflicting replay, distinct partial refunds, cross-venue replay, and concurrent duplicate requests.

## Release boundary

This adapter remains deterministic, in-memory and offline. No processor SDK, credentials, network calls, real transaction, settlement claim or receipt of funds is involved. Do not expose it as a production payment endpoint. Existing broader authentication, CSRF, venue authorization and deployment gates remain unchanged.

## Execution evidence

- Source inspected at `develop`: `payment_mock.py` and `test_payment_mock.py`.
- Test execution: **not run** in this review-only increment; repository source was inspected remotely and no executable checkout was available in this run.
- No production data or secrets were introduced.
