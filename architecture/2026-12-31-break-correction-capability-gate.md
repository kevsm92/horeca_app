# 2026-12-31 — Explicit capability gate for break-correction decisions

## Increment

The manager decision command now requires a trusted authorization callback for the specific break-correction review capability in the server-derived venue. A generic manager or owner role alone is insufficient.

## Enforcement

- The command derives venue and actor from the authenticated principal.
- It requires manager_can_review(venue_id, actor_id) to be callable and return true before opening the write transaction.
- Missing, non-callable, or denied capability fails closed with PermissionError.
- The request body cannot choose the venue or reviewer identity.
- Existing same-employee self-approval denial, request revision guard, append-only decision ledger, and no-attendance-mutation semantics remain unchanged.

## Focused tests

backend/test_break_correction_decisions.py adds coverage for generic-role denial with zero database mutation and verifies that the capability check receives the trusted venue and actor identifiers. Existing approval, rejection, self-approval, cross-venue, stale-revision, audit immutability, and migration-constraint tests remain in the file.

## Integration boundary

No HTTP route or permission provider is added. The authenticated Python application must supply a server-side capability resolver before this command is used in production. No deployment, payroll adjustment, real attendance modification, or external communication is involved. Synthetic fixtures only; €0 spend.
