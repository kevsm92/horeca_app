# Weekly roster publication contract (v1)

Status: design contract only; no HTTP route or persistence implementation is claimed.
Scope: manager-authorized publication of a venue's weekly roster. Synthetic data only.

## Command

A publish request identifies the target week and carries the revision the manager last read. The venue is resolved from the authenticated server-side session, never from a request field.

- Week: ISO date for the Monday in the venue's configured timezone.
- Expected revision: non-negative integer.
- Idempotency key: unique per authenticated actor and venue for a bounded retention window.
- Changes: validated shift identifiers and proposed values; no client-supplied venue ownership.

## Atomic rules

Within one database transaction:
1. Authenticate the session and authorize the manager role for the resolved venue.
2. Load the venue/week roster revision and compare it with expected revision.
3. Reject stale revisions with a conflict response; do not overwrite concurrent edits.
4. Validate every referenced staff member and station belongs to the same venue.
5. Reject invalid intervals, duplicate shift identifiers, and overlapping shifts for the same staff member unless an explicitly modelled exception policy permits them.
6. Persist the publication snapshot and increment revision exactly once.
7. Record actor, venue, week, previous/new revision, timestamp and change summary in an append-only audit event.
8. Commit atomically; on any failure, persist neither partial shifts nor a revision increment.

## Response semantics

- Success returns the new revision, publication timestamp and stable snapshot identifier.
- Stale expected revision returns conflict plus the current revision; it must not silently merge.
- Replayed idempotency key returns the original result only when the request fingerprint matches; key reuse with a different payload is rejected.
- Unauthorized, cross-venue and unknown-resource cases must not disclose whether another venue's staff or station exists.

## Attendance boundary

A published shift is a schedule, not proof of attendance. Actual presence is derived only from authorized kiosk punch events. Scheduled, clocked-in, clocked-out and unknown remain distinct states. No mobile punch flow, employee scoring, automatic discipline or inferred attendance.

## Minimum focused tests required before implementation is exposed

- Manager in venue A can publish; non-manager cannot.
- Venue A cannot publish shifts referencing venue B staff/stations.
- Two writers using the same expected revision: exactly one succeeds; the other receives conflict.
- Failed validation leaves snapshot, revision and audit log unchanged.
- Identical idempotent retry returns the original result; changed payload under same key is rejected.
- Overnight shifts use venue timezone-aware instants and overlap checks correctly.
- Schedule publication never creates an attendance/punch event.

## Release gates

Implement in the existing Python persistence/application layer only after its current source and transaction boundaries are inspected. Keep the route private until session authentication, CSRF/origin protection, server-derived tenant scope, role authorization, secret hygiene and negative tests are verified. No public deployment, real staff data, notifications or additional spend.
