# Weekly roster publication: revision and conflict contract

Status: implementation contract; not evidence that an HTTP route or database transaction is currently exposed.

## Scope

This increment defines the server-side atomic publish operation for a venue's weekly roster. It covers scheduled shifts only. Attendance remains a separate fact: a scheduled shift must never create a clock-in/presence record. Use fictional staff and station identifiers in all fixtures.

## Command

`publish_roster(venue_id_from_authenticated_context, week_start, expected_revision, actor_id_from_authenticated_context)`

The caller supplies the week and expected revision only. Venue and actor identity are resolved by the authenticated server context, never accepted from request JSON. Require a manager/owner permission scoped to that venue.

## Atomic invariants

1. The target week is a local calendar week beginning Monday in the venue's configured IANA timezone; persist instants in UTC and retain the venue timezone used to interpret wall times.
2. Every shift, staff member and station referenced by the candidate roster belongs to the resolved venue and is active/eligible for the assignment.
3. Start precedes end after timezone resolution. Overnight shifts are represented with an end instant on the following local date; ambiguous/nonexistent DST wall times require an explicit disambiguation policy and must not be guessed.
4. A staff member cannot have overlapping published shifts. A station's configured simultaneous capacity cannot be exceeded. Evaluate conflicts against the entire candidate week and relevant adjacent shifts, not only the edited row.
5. Publish is one database transaction: compare-and-swap the current roster revision against `expected_revision`, validate all constraints, write the immutable publication snapshot and audit event, and increment the revision. Any failure rolls back every write.
6. A stale revision returns a conflict with the current revision; it must not silently overwrite or merge concurrent edits.
7. Repeating a publish against an already-published identical revision is an idempotent no-op or a deterministic conflict; it must not create duplicate publication/audit records.
8. Publication changes planned work only. It never writes punches, break events, payroll values, employee scores or notifications.

## Minimal response semantics

- `published`: new revision and publication timestamp (UTC), plus the venue timezone and week start.
- `revision_conflict`: current revision; no mutation.
- `validation_failed`: stable machine-readable constraint codes; no mutation.
- `forbidden`: caller lacks manager permission for this venue.
- `not_found`: referenced staff/station is absent or outside the venue; avoid leaking cross-venue existence.

Do not return other venues' identifiers or records in errors.

## Transactional test matrix

| Case | Expected result | Persistent side effects |
|---|---|---|
| Authorized valid roster, expected revision matches | Published, revision +1 | One snapshot and one audit event |
| Two concurrent publishers use same revision | Exactly one succeeds | One revision increment and one snapshot |
| Stale expected revision | Conflict | None |
| Overlapping shifts for same staff member | Validation failure | None |
| Station capacity exceeded | Validation failure | None |
| Foreign-venue staff or station reference | Not found/validation failure | None; no cross-venue details |
| Unauthorized role | Forbidden | None |
| Retry same publication request | Deterministic idempotent result | No duplicate snapshot/audit |
| Cross-midnight shift | Accepted only when resolved end instant is later | One valid snapshot |
| DST ambiguous/nonexistent local time without explicit resolution | Validation failure | None |
| Publish roster with no punch records | Scheduled shifts published; attendance remains unknown/off-shift | No punch rows created |

## Integration boundary and release gate

The operation belongs in the Python persistence/domain layer, not a Node service or browser-only state. Enforce the revision compare-and-swap and validation inside the same SQLite transaction (or equivalent transactional database boundary). A future HTTP adapter must derive venue and actor from authenticated session context and apply CSRF protection to cookie-authenticated mutations. Do not expose this command publicly until authentication, authorization, CSRF, tenant isolation and secret handling are independently verified.

This contract is synthetic-data-only. No staff communications, external calendar writes, mobile punches, payroll exports, live deployment or additional spending are part of this increment.
