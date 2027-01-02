# Analytics data-retention register

**Status:** implementation prerequisite; policy proposal, not a legal retention determination.
**Scope:** manager operational analytics and report exports only.
**Environment:** synthetic data; offline/local; €0 additional spend.

## Retention classes

| Data class | Minimum necessary content | Default handling | Disposal / review trigger |
|---|---|---|---|
| Aggregate query result | Metric key, value, unit, period, source status, definition version | Compute on demand; do not persist by default | Discard after response unless a manager explicitly creates an authorized export |
| Saved aggregate snapshot | Above fields plus generated-at, venue timezone, source watermark and immutable snapshot ID | Persist only for a documented operational purpose and approved schedule | Scheduled review against the venue's approved retention schedule; delete or anonymize when purpose expires |
| Export artifact | Scoped aggregate snapshot and export manifest; no row-level guest/staff details | Short-lived private artifact; access-controlled, no public URL | Expire at configured artifact TTL; revoke access immediately on authorization withdrawal |
| Export access audit | Actor/principal reference, venue, report definition, period, timestamp, outcome | Keep separately from report contents; append-only | Retain only for the approved security/accountability period |
| Source operational events | No duplicate copy in analytics store | Remain governed by the source domain's own retention policy | Analytics must not extend source retention |

No numeric retention period is asserted here. Before production, the controller/venue must document the purpose, applicable Belgian/EU legal or contractual obligation, start event, period, deletion method, exceptions/holds, responsible owner and review date for each class. A configured TTL is not evidence that the underlying period is lawful.

## Required controls

1. **Purpose limitation:** each persisted snapshot/export has a named operational purpose and owner; otherwise compute transiently.
2. **Data minimization:** aggregate by venue, period and station only where needed. Exclude guest names, contact details, staff names, free text, absence reasons, health data and payroll fields.
3. **Small-cohort risk:** do not persist or export granular cohorts that could reveal an individual. Apply a documented, approved suppression/coarsening threshold before production; until approved, disable those breakdowns.
4. **Venue isolation:** bind every artifact to the server-resolved venue and authorization context. Never accept a client-supplied venue as authority.
5. **Export safety:** private storage only; no public links, email delivery or third-party transfer. Record export creation and access without copying its contents into the audit record.
6. **Deletion verification:** expiry jobs must record artifact identifier, policy version, completion time and outcome, without retaining deleted report contents. Failed deletion is an alert, not a silent success.
7. **Legal hold:** only an explicitly authorized, documented hold may suspend disposal; record scope, approver, reason, review date and release event.
8. **Correction provenance:** corrected source events create a new report snapshot/version. Never silently rewrite an already issued export.
9. **Employee safeguards:** no individual productivity ranking, behavioural profile, automated sanction or employment decision from operational aggregates.
10. **Deployment gate:** do not expose report endpoints or exports until authentication, manager authorization, CSRF, server-derived tenant isolation, secret hygiene and focused negative tests pass.

## Acceptance checks for a future implementation

- Transient query leaves no persisted report artifact.
- Export TTL expiry removes the artifact and records a content-free outcome.
- A failed deletion is surfaced and retried under a bounded policy.
- Revoked manager access blocks subsequent reads and export downloads.
- Cross-venue artifact identifiers are denied.
- Export manifest records definition version, source watermark, venue timezone, period, generated-at and integrity digest.
- Small-cohort suppression is applied before serialization, not only in the UI.
- Legal hold requires explicit authorized approval and has a review/release trail.

## Dependencies / open decisions

- Venue/controller-approved retention schedule and lawful-basis assessment.
- Approved small-cohort threshold and export TTL.
- Verified private artifact storage and deletion semantics.
- Authenticated Python API, manager RBAC, CSRF and venue-isolation implementation.
- No production retention values or external export delivery until these dependencies are independently verified.
