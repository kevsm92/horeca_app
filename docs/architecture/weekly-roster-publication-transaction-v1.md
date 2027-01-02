# Weekly roster publication: atomic revision protocol v1

**Date:** 2027-01-01  
**Scope:** one bounded backend contract increment for issue #4. This specification defines the transaction boundary for publishing an edited weekly roster. It does not claim that a Python HTTP route or persistence implementation exists.

## Why this increment

The current repository documents a fictional weekly React roster and a separate employee read/discrepancy workflow. Publishing controls are intentionally disabled in the UI. The staff architecture also requires venue-scoped authorization, immutable provenance, and explicit handling of schedule changes. This document closes one specific gap: how a manager publishes a complete roster revision without exposing a partial week or overwriting a concurrent edit.

## Aggregate and revision model

A roster aggregate is keyed by the server-resolved `venue_id` and ISO week start (Monday, venue-local calendar). It contains:
- `draft_revision`: monotonically increasing integer for edits to the draft;
- `published_revision`: last atomically published revision, nullable before first publication;
- `published_at_utc`, `published_by_actor_id`, and the venue IANA timezone captured for display;
- immutable published shift snapshots, each with opaque shift ID, employment-episode reference, role/station references, UTC start/end instants, and the original local-time/offset representation needed to explain DST resolution.

Draft edits and published snapshots are distinct. A draft edit never mutates a published snapshot. Republishing creates a new immutable snapshot; historical employee acknowledgements and discrepancy reports remain bound to the exact earlier revision.

## Publish command

A manager submits only:
- the target week start;
- the expected `draft_revision`;
- an idempotency key;
- an optional human-readable publication note with a strict length limit.

The server derives actor, venue and capabilities from the authenticated principal. The request must not choose a venue, publisher identity, employee identity, or published revision. Shift content is already in the authorized draft; publication is not a bulk client-side replacement operation.

## Required transaction sequence

Within one database transaction, using a compare-and-swap revision guard:

1. Resolve the active principal, venue membership and explicit `roster.publish` capability; fail closed if any authorization input is unavailable.
2. Lock or serialize the venue/week aggregate. Read the current draft revision and reject if it differs from `expected_draft_revision`.
3. Validate every shift against active employment episode, same-venue role/station grants, valid UTC instants, positive duration, and the venue's explicitly configured overlap/coverage constraints.
4. Check pairwise staff overlaps and any venue/table-independent staffing constraints against the complete proposed week, not merely the changed row. Check cross-midnight shifts by UTC interval intersection.
5. Run only legally configured and independently validated working-time rules. If the applicable PC/CBA, contract or work-regulation context is unknown, record a review-required result and do not claim legal compliance. A legal-review warning must not be converted to a pass by a client flag.
6. Insert a new immutable published revision and its shift snapshots; advance `published_revision` using a conditional update on the prior aggregate revision.
7. Append a publication audit event containing actor reference, venue, week, previous/new revision, server timestamp, idempotency key digest and validation outcome. No unnecessary employee personal data or raw idempotency key is copied to logs.
8. Commit. If snapshot insertion, audit insertion, or revision advancement fails, roll back the entire operation.

A uniqueness constraint on (venue, week, published_revision) and a unique idempotency record prevent duplicate publication. The idempotency record and audit event must commit in the same transaction as the publication.

## Conflict and failure semantics

- Stale expected revision: return a conflict with the current revision number only to an authorized manager; do not publish.
- Same idempotency key and same command: return the original publication result without creating another revision or audit event.
- Same idempotency key with a different command: reject as an idempotency conflict.
- Invalid shift, overlap, inactive staff episode, missing station grant, or failed configured rule: publish nothing and return field-scoped validation errors that do not reveal cross-venue records.
- Unknown or legally unconfigured working-time rule: preserve the roster as a draft and surface a manager review requirement; never claim the roster is compliant.
- Audit/storage failure: fail closed and roll back; never publish without provenance.
- Concurrent publish attempts from the same expected revision: at most one succeeds. The loser receives a stale-revision conflict.

## Read and downstream invariants

- Employee self-service reads only the latest published snapshots assigned to the authenticated employee's active employment episode; never draft rows or another employee's schedule.
- Employee acknowledgement is bound to the exact published revision and is not consent, attendance, or waiver.
- A later publication does not rewrite previous snapshots, acknowledgements, or discrepancy reports.
- Shift-triggered task generation consumes a committed publication event through an idempotent outbox; it must not run inside a partially completed publish or create duplicate task assignments on replay.
- No attendance is inferred from a published shift. Actual presence remains sourced only from approved venue-bound kiosk events.
- No email, SMS, push, payroll, or external communication is triggered by publication in this prototype.

## Focused acceptance test vectors

1. Authorized manager publishes expected draft revision N: exactly one immutable revision N is visible to the employee read model.
2. Manager with no `roster.publish` capability cannot publish, even with a valid-looking request body.
3. Client-supplied venue/actor/publisher IDs are ignored or rejected; server principal determines scope.
4. Two concurrent requests for revision N: exactly one publishes; the other conflicts; one publication audit event exists.
5. Replaying the same idempotency key and command returns the original result with no extra revision, audit event, or outbox event.
6. Reusing an idempotency key for a different week or revision is rejected.
7. One invalid or overlapping shift causes the entire weekly publication to roll back.
8. A shift crossing midnight is checked as an instant interval and is not truncated at the local date boundary.
9. DST ambiguous/nonexistent local inputs must already have an explicit offset/instant resolution; unresolved values are rejected.
10. Audit insert failure leaves published revision unchanged and no partial snapshots visible.
11. Republishing after a draft edit creates a new revision; earlier employee acknowledgement and discrepancy report remain attached to the prior revision.
12. Cross-venue employment/station references are rejected without disclosing whether the foreign record exists.
13. Missing legal context yields a review-required status, never an automatic legal-compliance pass.
14. Publishing creates no attendance events and sends no external notifications.

## Implementation gate and next dependency

The repository paths inspected for this increment expose architecture documents and a README, but no verified Python HTTP application, roster persistence module, migration system, or executable backend test harness. Therefore this run delivers a versioned contract only; it does not claim executable implementation or passing tests. Next implementation dependency: recover/inspect the actual Python source and test configuration on `develop`, then implement the transaction and constraints in the existing SQLite/domain layer before adding any HTTP route. Keep route exposure blocked until authenticated principal resolution, CSRF/origin protection, venue RBAC and negative tests are verified.

## Legal research boundary

Belgian working-time limits and derogations depend on the applicable legal and sectoral context. The official FPS Employment page describes the general framework and notes sectoral exceptions: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and. The FPS also explains that work schedules and work regulations have formal requirements, including changes introduced from 1 June 2026: https://werk.belgie.be/nl/news/modernisering-van-het-arbeidsrecht-vanaf-1-juni-2026-nieuwe-maatregelen-die-uitvoering-geven. These sources were checked on 2027-01-01 and are design references, not a legal determination for a particular venue or employee. Verify the applicable PC 302 instruments, collective agreements, employment contract and work regulations before enabling automated validation or payroll-related use.
