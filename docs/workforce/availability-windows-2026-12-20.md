# Workforce feature note: availability windows (2026-12-20)

## Scope

Define the next small workforce-domain increment: staff-declared availability windows. This is a planning contract only; no executable workforce source was discoverable in the current repository snapshot, so this note does not claim implementation.

## Domain contract

An availability window belongs to exactly one venue-scoped staff identity and contains:
- stable opaque ID;
- venue ID and staff ID (both resolved/authorized server-side in any future API);
- local start and end date-time plus an IANA timezone;
- kind: `available` or `unavailable`;
- optional staff-authored note with a strict length limit;
- created/updated timestamps and a monotonically increasing revision.

Require start < end after timezone resolution. Reject invalid or unknown IANA zones, ambiguous/nonexistent local times unless the caller supplies an explicit UTC offset/fold choice, and overlapping contradictory windows for the same staff member unless a future explicit precedence policy is approved. Preserve the submitted timezone and normalized UTC instants; do not silently reinterpret old records when venue timezone changes.

## Authorization and privacy

- Staff may read and amend only their own availability; authorized venue managers may read it for roster planning.
- Every query is constrained by a server-derived venue and staff scope; never accept venue identity as authority from request JSON.
- Do not expose notes to broad staff audiences. Avoid health, family, religion, or other sensitive explanations; availability is not an absence/diagnosis record.
- Availability is a preference/input, not proof of attendance, a clock punch, a contractual entitlement, or a disciplinary signal.
- Record actor, timestamp, and before/after revision in an append-only audit event. Corrections remain visible; do not overwrite history.
- No automatic penalties, wage changes, shift assignment, or employee scoring may result from an availability conflict.

## Concurrency and future acceptance tests

A future write must require an expected revision and fail with a conflict on stale updates. Tests must cover cross-venue access denial, staff self-scope, manager authorization, invalid intervals, DST gap/fold handling, revision conflicts, audit provenance, and ensuring availability never implies clocked-in presence.

## Dependencies / release gates

Implementation depends on verified staff identity and venue authorization primitives, an authenticated Python API, a defined timezone policy, and a migration/test harness. Keep all examples synthetic. No external communications, integrations, public endpoint, or additional spend are authorized by this note.

## Backlog

- [ ] Inspect and recover the actual workforce source tree before implementing this contract.
- [ ] Implement persistence and revision-checked writes behind verified authentication/RBAC.
- [ ] Add focused unit and tenant-isolation tests.
- [ ] Connect availability to manager roster conflict hints only; never auto-publish shifts.
