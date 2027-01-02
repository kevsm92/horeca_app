# 2026-12-28 — Apply an approved shift-swap offer atomically

## Delivered increment

Added an offline SQLite transaction that applies one manager-approved, recipient-accepted shift-swap offer to the venue's weekly roster snapshot. The transaction moves the offered shift from the original employee to the accepting employee, advances the roster revision, marks the offer as `roster_changed`, and appends immutable evidence.

## Preconditions and safeguards

- Manager identity, venue, actor, role, and `staff.shift_swap.review` capability are supplied by the trusted caller; venue scope is derived from that principal.
- The manager cannot be either shift-swap participant.
- The persisted offer must be manager-approved, must retain recipient acceptance provenance, and must not already have mutated the roster.
- The persisted manager-review ledger must contain an approval; application time cannot precede review time.
- The offer revision and current weekly snapshot revision must equal the caller's exact expected revision.
- The offered shift must occur exactly once and still belong to the offering employee.
- Every shift in the snapshot must be venue-scoped and have a valid timezone-aware interval.
- Existing same-person overlap detection is re-run after reassignment. A conflict rejects the whole operation.
- SQLite `BEGIN IMMEDIATE`, conditional revision updates, a unique offer constraint, and one append-only ledger row prevent partial or repeated application.

## Explicit boundaries

This is an offline domain/storage adapter, not an HTTP endpoint. It sends no employee notifications and does not change attendance, break records, payroll, or pay. It does not independently verify recipient employment status, station qualification, availability, contractual rest compliance, or legal approval requirements; those remain prerequisites for a future authenticated manager workflow. A roster mutation is not a legal determination that the shift exchange complies with Belgian employment rules.

## Focused verification

Five synthetic SQLite tests cover successful atomic transfer/revision advancement, overlap rollback, stale revision, participant self-application denial, duplicate application rejection, and append-only evidence. The test is isolated from live staff data and external services.

The latest pre-change GitHub Actions run for develop (run 1079, 2026-12-28 09:00 UTC) failed during collection with 155 `ModuleNotFoundError` errors for backend sibling imports. This pre-existing repository-wide collection failure is not caused or resolved by this increment; full CI remains a gate.

## Next dependencies

1. Revalidate recipient membership, station qualification, availability, and configured rest rules inside the same transaction before applying a roster transfer.
2. Add explicit approve-vs-withdraw/retract concurrency tests against the canonical offer row.
3. Repair the repository-wide pytest import-path collection failures, then rerun the full suite.
4. Keep HTTP exposure blocked until authenticated API, CSRF, venue isolation, and authorization gates pass.
