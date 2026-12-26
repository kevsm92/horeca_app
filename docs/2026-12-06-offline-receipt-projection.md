# 2026-12-06 — Offline receipt projection

## Scope
Added a pure Python receipt projection for the existing offline payment mock. It renders a plain-text receipt from immutable synthetic receipt/line records; computes line extensions, subtotal, tip and total exclusively in integer cents; and requires an ISO-8601 issue timestamp with an explicit timezone.

The output prominently says **SIMULATED RECEIPT (NOT PROOF OF PAYMENT)** and that no funds were collected. It is not a tax invoice, fiscal receipt, payment confirmation, settlement record or customer communication.

## Validation
Focused command: `python -m unittest -v test_payment_receipt` (8 test cases).
The suite covers integer-cent arithmetic, explicit tip totals, mock-only wording, bool/float rejection, timezone-aware timestamps, empty lines, negative tips and invalid renderer input.

## Boundaries
No changes to payment authorization/capture/refund state, no persistence, no external provider, no real transaction and no PII. Receipt identity and venue/payment references are supplied by the caller; this projection does not prove those references exist or that a payment was captured. Production use would require a durable trusted payment/receipt ledger and jurisdiction-specific fiscal review.
