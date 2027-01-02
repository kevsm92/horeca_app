# Weekly roster publication and revision contract

Status: design-only increment; no executable roster mutation API or database implementation is claimed.
Date: 2027-01-01
Target: `develop`
Scope: atomic publication of a manager-edited weekly roster snapshot. Employee self-service reads, availability requests, shift swaps, kiosk attendance, and operational KPI aggregation are separate slices.

## Invariants

1. A venue has one authoritative roster revision stream. Every draft is scoped to one venue and a bounded week range; the venue ID is resolved from the authenticated manager principal, not accepted as authority from request data.
2. Published revisions are immutable snapshots. Editing a published schedule creates a new draft based on a specific published revision; it never edits the historical snapshot in place.
3. Draft changes are not visible to employee self-service and do not create actual attendance. A schedule is never evidence that a worker clocked in.
4. Publishing requires an explicit expected base revision and a venue-scoped roster-publish capability. Stale drafts fail with a conflict; they are not silently rebased or overwritten.
5. Every published shift references an active venue employment episode and valid role/station assignment. HR-sensitive fields are excluded from roster payloads.
6. All writes, revision increments, and audit events commit atomically. If the audit write fails, publication fails and no new revision becomes visible.

## Minimal data model

- `roster_stream`: opaque ID, venue ID, week start, timezone, current published revision.
- `roster_draft`: opaque ID, stream ID, base revision, draft revision, state (`DRAFT`, `PUBLISHED`, `ABANDONED`), created/updated actor and server timestamps.
- `roster_shift`: opaque shift ID, draft ID, employee employment-episode ID, role/station IDs, start/end UTC instants, IANA venue timezone, optional break plan reference, and row revision.
- `roster_publication`: stream ID, monotonically increasing revision, immutable snapshot reference/hash, publisher, server publication timestamp, source draft ID.
- `roster_audit_event`: venue, actor, action, target, expected/current revision, reason, server timestamp, correlation ID.

Use integer revisions and opaque identifiers. Do not copy contact details, pay rates, absence diagnoses, manager notes, or unrelated HR attributes into roster snapshots.

## Publish transaction

1. Authenticate the manager and resolve active venue membership and the explicit publish capability.
2. Load the target stream and compare its current revision with the request's `expected_revision`.
3. Validate that the draft belongs to this stream and is still a draft based on that exact revision.
4. Validate each assigned employment episode is active for the relevant interval and belongs to the same venue. Validate role/station eligibility using configured venue rules.
5. Validate each shift has a positive duration and unambiguous UTC start/end instants. Preserve IANA timezone and explicit offsets for local-time input; reject DST gaps and require disambiguation for overlaps.
6. Reject same-worker overlapping shifts, including cross-midnight overlaps, using UTC intervals. Do not assume adjacent shifts are legally compliant: any minimum-rest or maximum-hours check must use a separately reviewed, venue-configured Belgian/sector rule set.
7. Validate configured coverage constraints. If a constraint is not configured or its source data is unavailable, report it as unknown rather than inventing a pass or zero staffing.
8. In one database transaction, compare-and-swap the stream revision, write the immutable publication snapshot, increment the revision, mark the draft published, and append audit provenance.
9. Return the new revision and publication timestamp. No external notifications are sent by this increment.

## Conflict and idempotency behavior

- Require an idempotency key for publication. Same key + same request returns the original publication result; same key + changed payload is rejected.
- Two concurrent publishes based on the same revision must yield at most one success. The loser receives a conflict containing the current revision, without revealing another venue's data.
- A retry after a timeout must not create another revision.
- A manager must explicitly create/rebase a new draft after a conflict. Rebase is a visible operation that records source revision and actor; never silently merge changes.
- If a shift or employee becomes ineligible between draft editing and publication, publication fails and identifies only the minimum authorized validation error.

## Suggested API boundary (not enabled)

- `GET /api/v1/manager/rosters?week_start=YYYY-MM-DD`: read venue-scoped revision metadata and authorized roster snapshots.
- `POST /api/v1/manager/rosters/drafts`: create a draft from an explicit base revision.
- `PUT /api/v1/manager/rosters/drafts/{draft_id}`: update draft shifts with row revisions.
- `POST /api/v1/manager/rosters/drafts/{draft_id}/publish`: publish with expected stream revision and idempotency key.

These are proposed shapes only. Do not expose routes until authentication, CSRF/origin protection, server-derived venue context, role authorization, secret hygiene, persistence transactions, and negative tests are verified.

## Focused acceptance tests required before implementation

1. A manager can publish a valid synthetic roster and receives exactly one incremented revision.
2. A stale expected revision is rejected; the current published snapshot remains unchanged.
3. Two concurrent publishes from one base revision produce exactly one publication.
4. Same idempotency key and payload replay returns the same publication; changed payload reuse is rejected.
5. A manager for venue A cannot read, edit, or publish a venue B roster, including by guessed draft or shift ID.
6. An inactive or foreign-venue employment episode cannot be assigned.
7. Overlapping shifts for one employee are rejected, including a shift crossing midnight.
8. DST gap input is rejected and DST overlap input requires an explicit offset/instant.
9. Failed audit persistence or transaction rollback leaves both revision and visible snapshot unchanged.
10. Editing after publication creates a new draft; the prior snapshot and its employee acknowledgements remain unchanged.
11. Draft/unpublished shifts are not returned by the employee published-shift read model.
12. Publishing a schedule does not create attendance events, send messages, or trigger payroll actions.

## Dependencies and non-goals

The repository's workforce architecture already defines venue-scoped staff identities, kiosk-only time capture, employee shift visibility, availability and swap requests. This increment adds the missing publication concurrency boundary; it does not re-specify those workflows. Before coding, inspect the current Python storage and authorization modules, then implement the transaction and focused tests in the existing framework. No live staff records, mobile punches, external notifications, payroll submission, public deployment, paid services, or additional spending are authorized.
