# Weekly roster write contract v1

Status: implementation contract; not an exposed API
Date: 2026-12-19
Target branch: develop
Scope: one bounded prerequisite for issue #4 — safe manager roster edits and publication.

## Boundary

The schedule is owned by the main HORECA Python domain. HORECA Time remains a separate attendance authority. A scheduled shift is never evidence that an employee is present. This contract does not add mobile punches, payroll, notifications, or a public endpoint.

All identities and examples remain synthetic. The HTTP surface stays disabled until authenticated session handling, CSRF protection, manager capability checks, server-derived venue scope, secret hygiene and negative tenant tests are verified.

## Shift aggregate

A shift belongs to exactly one server-resolved venue and contains:
- stable shift ID and venue ID;
- stable staff ID and station/role assignment;
- local start and end datetimes plus an IANA venue timezone;
- resolved UTC instants for ordering and overlap checks;
- status: DRAFT, PUBLISHED, CANCELLED;
- aggregate revision (positive integer);
- created/updated actor and server timestamps.

Require end instant strictly after start instant. Resolve ambiguous/nonexistent daylight-saving local times explicitly; reject unresolved wall times rather than guessing. Overnight shifts are valid when the end instant is later than the start instant and the UI clearly indicates the next day.

## Mutation contract

A manager mutation must supply the expected aggregate revision. The server:
1. authenticates the session and checks the manager capability;
2. derives venue scope from the trusted session, never a request body/query parameter;
3. loads the shift within that venue;
4. rejects a missing/stale revision with a conflict response and current revision (no last-write-wins);
5. validates staff and station membership in the same venue, time ordering, allowed status transition and overlap policy;
6. applies the change and increments revision in one SQLite transaction;
7. appends an audit record containing actor, venue, shift ID, prior/new revision, changed field names, reason and server timestamp;
8. commits both records atomically.

Do not return another venue's existence or revision: out-of-scope IDs behave as not found. Do not silently overwrite concurrent changes.

## Publication

Publishing is a distinct manager-authorized transition from DRAFT to PUBLISHED, with the same expected-revision check and transaction. Re-publication without a state change is idempotent and must not emit a second publication event. A later edit to a published roster is an explicit new revision and must be audited; it must not rewrite history.

A transactional outbox event may be emitted in the same transaction with event ID, venue ID, roster/shift ID, revision and event type. Consumers deduplicate by event ID. No email, SMS, push or external calendar delivery is performed.

## Overlap and concurrency

For a given venue/staff member, reject overlapping active shifts using UTC intervals (half-open [start,end)); adjacent shifts are allowed. Validate inside the write transaction, not only in application preflight. If SQLite is used, acquire the write reservation before checking overlaps (for example, BEGIN IMMEDIATE) and enforce a database-level uniqueness/idempotency constraint where applicable. Two concurrent requests that would create overlapping shifts must not both succeed.

Station coverage conflicts are a separate policy and must not be inferred from staff overlap rules. Do not prohibit legitimate concurrent assignments without an explicit venue policy.

## Minimal verification matrix

- manager from venue A can mutate only venue A; venue B manager cannot read or mutate A;
- non-manager cannot create, edit or publish;
- stale expected revision returns conflict and leaves shift/audit unchanged;
- two concurrent overlapping shift inserts for the same staff member yield exactly one success;
- adjacent shifts are accepted; overnight shifts compare correctly across midnight;
- invalid or unresolved DST local times are rejected;
- failed audit/outbox insertion rolls back the shift mutation;
- repeated publish request does not duplicate publication event;
- schedule status and actual attendance remain separate data sources.

## Current implementation status and blockers

This document records the contract only. The repository README describes a framework-neutral operational KPI slice and says authentication, RBAC, venue resolution and live adapters remain release-gated. No verified Python HTTP route or roster mutation implementation was inspected in this run. Therefore no API is claimed as implemented and no endpoint is enabled.

Next dependency: inspect the Python source tree and existing SQLite transaction helpers, implement the service-level expected-revision/overlap transaction with focused tests, then add an authenticated manager route only after the security gates above are demonstrated.
