# 2026-12-21 — Recurring availability withdrawal

## Increment

Add a pure-Python, revision-checked withdrawal operation for an employee's
own recurring weekly availability preference. This completes the employee
self-service lifecycle's first explicit opt-out action without changing a
published roster or creating an attendance event.

## Contract and safeguards

- Authentication and venue, employee and actor identities come from the
  trusted principal; caller-supplied identity is never accepted.
- The preference must belong to that same venue and employee, be active, and
  match the caller's exact positive integer expected revision (booleans are
  rejected as integers).
- Withdrawal is a new revision, not deletion. The prior object is not mutated.
- An append-only event records the actor and server-supplied timezone-aware
  timestamp normalized to UTC.
- A stale revision, repeated withdrawal, missing identity, invalid timestamp
  or cross-tenant record fails closed.
- The function does not publish or rewrite shifts, send notifications, infer
  absence, apply penalties, or change pay.

## Persistence boundary

The caller must atomically persist the revised preference and append the event,
enforce event/preference uniqueness and idempotency, and authorize reads through
the authenticated venue membership. This pure function is not an HTTP endpoint
or a substitute for transactional storage.

## Verification

Focused command: python -m unittest -v
backend.test_staff_recurring_availability_lifecycle

Eight tests cover successful revision/audit behavior, immutable input,
authentication, tenant/employee ownership, stale and boolean revisions,
repeat withdrawal, event/time validation and missing identity. Tests are
committed but were not executed in this connector-only environment.
Synthetic identifiers only; €0 spend and no external side effects.
