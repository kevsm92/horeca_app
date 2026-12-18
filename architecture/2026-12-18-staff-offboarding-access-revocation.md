# 2026-12-18 09:00 — Staff offboarding and access-revocation boundary

**Milestone:** one bounded workforce-foundation increment defining a safe, auditable offboarding transaction. This is an architecture contract only; it does not add or expose an endpoint.

## Verified starting point

- Repository: `kevsm92/horeca_app`, target branch `develop`.
- Head inspected before this increment: `733fac738f1e820b06a5c702fa4553ede02c09bf` (07:04Z, 18 Dec 2026), message: `docs: specify concurrency-safe weekly roster revision contract`.
- Earlier workforce contracts already cover invitation issuance/claim boundaries, membership lifecycle, shift-swap consent withdrawal, and manager decision transactions. This document does not redefine those workflows.
- The latest inspected branch history includes repeated CI collection/import diagnoses. No local execution environment or test runner was available through this GitHub-only session; therefore no test pass is claimed.

## Lifecycle distinction

Offboarding is not deletion of a person, historical shifts, attendance, break events, approved corrections, or audit evidence. It is a controlled end to an employment/venue relationship and a revocation of the affected venue membership's future access.

Keep these concepts separate:
- **Employment/engagement status:** a restricted HR record with effective date and allowlisted reason category.
- **Venue membership status:** active, scheduled-for-deactivation, deactivated.
- **Authentication account:** may be shared across legitimate venue memberships; do not globally disable it merely because one venue relationship ends.
- **Sessions and grants:** scoped to the membership and revocable independently of other memberships.
- **Historical operational records:** retained under an approved schedule and remain attributable to the original actor.

No free-text dismissal narrative, diagnosis, protected characteristic, or performance inference belongs in the operational offboarding event.

## Authorized command contract

A manager/owner/HR principal may request offboarding only with explicit capability `staff.membership.offboard`, scoped to the server-resolved venue and target membership. The caller cannot supply or override venue, actor, employment status, effective timestamp, permission set, or final membership state.

Require:
1. authenticated principal and CSRF-protected same-origin request when cookie sessions are used;
2. target membership loaded by membership ID **and** resolved venue;
3. expected membership revision and an allowlisted reason category;
4. effective time generated/validated server-side, with explicit timezone and no backdating by default;
5. a distinct confirmation for future-effective scheduling versus immediate access revocation;
6. an idempotency key scoped to venue, actor and operation.

A generic manager role without the capability is insufficient. HR-sensitive reason detail, if legally necessary, must be held in a separately authorized HR store; the membership event contains only a coarse category/reference.

## Atomic state transition and side effects

Within one database transaction:
1. Lock or compare-and-swap the target membership at its expected revision.
2. Set a pending effective deactivation or deactivate immediately, according to the explicitly selected mode.
3. Revoke all sessions, refresh credentials and delegated grants bound to **that membership only**. Never revoke another venue's membership/session.
4. Cancel or invalidate pending invitations and outstanding membership-scoped role grants; preserve immutable invitation and grant history.
5. Append one immutable offboarding event with venue, membership, actor, old/new revisions, effective timestamp, mode, reason category, and references to revocation records.
6. Commit membership state, revocations and audit event together. Any persistence failure rolls back the complete operation.

For future-effective offboarding, the scheduler is a trusted internal worker. It must re-check the membership revision and pending state at execution time, then perform the same atomic revocation. A reschedule/cancel operation requires a new revision and explicit authorization. Do not rely on a client clock or a best-effort asynchronous revocation that leaves a deactivated membership usable.

## Concurrency and idempotency

- Repeated identical request with the same idempotency key returns the original outcome and creates no second event.
- Reuse of that key with a different target, mode, effective date or reason conflicts.
- Concurrent offboarding requests produce one state transition and one event.
- A concurrent reactivation or role change invalidates a stale expected revision; no stale request may deactivate a newly revised membership.
- A future-effective job racing a manager cancellation serializes on membership revision/state; exactly one valid transition wins.
- Revocation failure must prevent final deactivation from committing. Do not report success while any membership-bound credential remains valid.

## Historical access and privacy

After offboarding:
- The former worker loses access to the venue immediately when immediate mode is chosen, or at the confirmed effective time for scheduled mode.
- The worker may retain a separate, authenticated route to legally required personal employment/time records only if a separately reviewed employee-access policy explicitly permits it; this must not restore operational venue access.
- Managers and HR receive only the minimum historical access justified by their capabilities. Sensitive HR material is not exposed through roster, dashboard, analytics or inspector evidence exports.
- Preserve audit provenance and immutable operational history; apply documented retention/deletion rules to contact identifiers and unnecessary personal data. Do not erase or rewrite historical actor attribution.
- No automatic disciplinary outcome, wage deduction, payroll export, external notification or legal conclusion follows from this state transition.

## Focused acceptance tests required before implementation

1. Unauthenticated, wrong-venue, non-authorized and missing-capability actors are denied.
2. Client-supplied venue/actor/effective timestamp/status/role fields cannot override server context.
3. Deactivation and all membership-bound session/grant revocations are atomic; injected audit/revocation failure rolls back.
4. A session for another venue membership remains valid; the target membership's sessions fail immediately after commit.
5. Invitation tokens for the target membership cannot be claimed after offboarding; their history remains auditable.
6. Stale revision and concurrent reactivation/role change produce conflict without partial revocation.
7. Concurrent duplicate offboarding yields exactly one terminal event; identical idempotent retry is stable.
8. Future-effective job honors server time, revision checks and cancellation race semantics.
9. Historical shifts, punches, breaks, corrections and audit records remain unchanged and attributable.
10. Operational roster/dashboard responses no longer disclose the former member's active status or contact details beyond their authorized retention policy.
11. HR-only reason detail is denied to ordinary managers and never appears in logs or analytics.
12. No external email, mobile punch, payroll, payment, or public endpoint is invoked.

## Implementation gate and next dependency

Do not expose an offboarding HTTP route until the Python session/CSRF, server-derived venue, capability/RBAC, transactional persistence and membership-bound session revocation paths have executable tests. The repository's pytest collection/import-root failures remain a prerequisite to restoring reliable verification; resolve the next concrete import failure narrowly rather than bypassing collection.

**Outcome:** offboarding semantics, revocation atomicity, historical-data preservation and test obligations are specified. No executable code changed; no tests were run. Synthetic data only, €0 spend, no account creation, communications, deployment or production access.
