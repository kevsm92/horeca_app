# Shift-swap offer expiry predicate — 2026-12-29

## Delivered increment

Added a pure Python temporal predicate, `shift_swap_offer_is_expired`, for the first implementation step in the 2026-12-29 expiry contract. It compares a persisted absolute deadline and a caller-supplied trusted current instant after UTC normalization. The deadline is inclusive: equality is expired.

The helper accepts aware `datetime` values or ISO-8601 timestamps (including `Z`), and rejects malformed or naive values. It has no database, scheduler, HTTP, notification, or roster side effects.

## Focused tests added

- Before, at, and after the deadline.
- Equivalent instants with different UTC offsets.
- Distinct occurrences of a repeated Europe/Brussels DST wall time.
- Naive and malformed deadline/current-time rejection.

## Boundaries

This is not the full expiry lifecycle. No offer deadline is created or persisted; no status transition, event append, scheduler, manager/recipient guard, or concurrent expiry handling is implemented. Callers must source `now` from a trusted server clock and the deadline from a persisted, versioned venue policy. Legacy offers remain unchanged.

Synthetic data only. No HTTP exposure, employee notifications, payroll effects, or external services.
