# 2026-12-28 — Manager shift-swap decision history read model

## Delivered increment
Added an offline SQLite read model for manager review decisions already recorded in the append-only `shift_swap_manager_reviews` ledger. It complements (and does not duplicate) the pending-review inbox and transactional decision writer.

## Contract and safeguards
- Requires an authenticated trusted manager principal, manager/owner/HR-manager role, nonblank staff and venue identities, and `staff.shift_swap.review`.
- Venue scope comes only from the principal; there is no caller-supplied venue selector.
- Returns newest-first decision evidence ordered by normalized UTC instant, not timestamp text with a bounded 1–100 result limit and explicit truncation.
- Validates stored decision enum, timezone-aware review timestamp, and agreement between ledger columns and the serialized evidence payload. Corrupt evidence fails closed.
- Returns only event/offer/actor identifiers, decision and review timestamp. It excludes offer notes, employee contact details, pay, attendance and health data.
- Read-only: no roster, attendance, time, payroll or notification side effects.

## Verification
Local focused command: `python -m unittest -v` in a temporary isolated directory — **6 tests passed**. Coverage: same-venue filtering and ordering, bounded pagination/truncation, authentication/role/capability/trusted identity, timezone validation, payload integrity and invalid decisions.

## Boundary
This is a domain read model, not an HTTP endpoint. It must not be exposed until the authenticated Python API, CSRF, venue isolation and authorization gates are independently verified. Synthetic identities only; no communications or production data.
