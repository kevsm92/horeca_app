# 2026-12-06 — Offline refund idempotency increment

## Change
The in-memory payment simulator now requires a nonblank refund operation idempotency key. The key is scoped by venue and payment; the request fingerprint includes the integer-cent amount. Exact retries return the original immutable Payment snapshot. Reusing the same key with a different amount is rejected. Different keys permit distinct intentional partial refunds, subject to the existing captured-amount ceiling.

Lookup, venue ownership, fingerprint comparison, balance validation, mutation and result recording all occur under the simulator's existing re-entrant lock. This prevents concurrent duplicate calls from applying the same logical refund twice.

## Focused regression coverage
The payment unit suite contains 10 tests covering authorization replay/conflict, capture, partial/full refunds, exact refund replay, conflicting replay, distinct partial operations, over-refund, cross-venue access, invalid transitions/money and concurrent duplicate requests.

Local command: `python -m unittest -v test_payment_mock`
Result: **10 tests passed**.

## Compatibility and limitations
Callers of `OfflinePaymentSimulator.refund` must now supply `idempotency_key`. The operation ledger and payment state remain in-memory only; they do not survive process restart and are not a durable financial ledger. This is a deterministic offline mock, not a payment processor or production refund API. No network calls, credentials, real transactions, receipts of funds or settlement claims are involved.

## Delivery
Source and focused tests committed to `develop`. `main` was not modified. No production data or secrets were added.
