# Versioned station staffing target configuration — 2026-12-30

## Scope

Define the next safe increment after the planning-only station target comparison. This document covers only manager-controlled target configuration lifecycle: draft, review, approval, effective dating, and immutable revision history. It does not change headcount aggregation or roster assignments.

## Domain contract

A target set is scoped to exactly one venue and contains a complete mapping of stable station IDs to non-negative integer target counts. Counts are venue planning inputs, never inferred statutory minima, legal advice, worker ratings, or disciplinary signals.

Each immutable revision records:
- stable target-set ID and venue ID;
- monotonically increasing revision number;
- station IDs and target counts as a complete snapshot;
- effective-from instant (timezone-aware UTC storage; venue timezone retained for display);
- authoring manager identity and creation timestamp;
- approving manager identity and approval timestamp, distinct from the author where the venue's separation-of-duties policy requires it;
- optional superseded revision reference and a human-readable change reason.

A revision's approval never rewrites an earlier revision. Corrections create a new revision. Draft revisions are not used in operational assessments.

## Lifecycle and invariants

1. A manager creates a draft against an expected current revision.
2. The server derives venue scope from the authenticated manager session; client-supplied venue IDs are rejected or ignored, never trusted.
3. The server validates that every station belongs to that venue, IDs are unique, counts are integers (booleans excluded) and non-negative, and the effective instant is timezone-aware.
4. Approval is an explicit manager action against the exact draft revision and its expected revision number. A stale revision returns a conflict and requires reload/review; no last-write-wins behavior.
5. Approved effective periods for one target set may not overlap. A new approved revision may supersede a prior revision only from its effective instant onward; historical assessments retain the revision that was effective at their evaluation instant.
6. Only approved revisions are eligible for station staffing assessment. No approved revision means target status is unavailable, not zero.
7. All create, edit, submit, approve, reject, and supersede actions append an audit event with actor, venue, revision, action, timestamp, and reason. Audit history is append-only.
8. No notification is sent externally. Any future reminder is an offline outbox event and must not expose individual employee details.

## Read model

A manager read returns the currently effective approved revision and, separately, any draft awaiting review. It includes revision/effective timestamps and source status. The API must not return staff identities or per-person attendance; station-level aggregates remain the only output for this planning view.

If the target source is absent or not yet effective, return an explicit unavailable status. Do not silently substitute zero targets. Historical comparisons must be reproducible by selecting the approved revision effective at the requested instant.

## Concurrency and authorization

- Require authenticated manager authorization for the venue on every read/write.
- Derive venue scope server-side and enforce it in every query and mutation.
- Use a transaction to compare expected revision, write the immutable revision, and append the audit event atomically.
- Return a conflict for stale expected revisions, duplicate effective revisions, overlapping periods, or approval of a changed draft.
- Employees receive no target-edit permission. No public or unauthenticated route is introduced.

## Focused acceptance tests for implementation

- Cross-venue station IDs and forged venue IDs are rejected.
- Employee/non-manager writes are denied; manager reads are venue-scoped.
- Boolean, negative, fractional, and duplicate station targets are rejected.
- Draft targets do not affect assessments; approved targets do.
- Missing and not-yet-effective target sources remain unavailable.
- A stale expected revision cannot overwrite a newer draft or approved revision.
- Concurrent approvals cannot create overlapping effective periods.
- Revisions and audit events are immutable and transactionally consistent.
- Historical assessment selects the revision effective at its evaluation instant.
- Read responses contain station aggregates only, with no staff identifiers.

## Delivery boundary

This is an architecture increment only. No database migration, API endpoint, notification, legal staffing rule, or production configuration is introduced by this document. Implementation must follow with focused tests before any route is exposed. Use fictional venue/station data in tests. No external service, payment, deployment, or spend is required.
