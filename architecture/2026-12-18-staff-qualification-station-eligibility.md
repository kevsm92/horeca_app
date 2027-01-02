# 2026-12-18 12:00 — staff qualification validity and station eligibility

**Milestone:** define a narrowly scoped, auditable qualification-to-station eligibility rule. This is a new workforce capability contract; it does not modify roster assignment code or assert legal certification.

## Baseline and reason for a contract-only slice

The current workforce stream already covers membership offboarding, availability review, shift-swap consent, onboarding readiness, and roster/attendance boundaries. The exact-head Python CI gate is documented as failing during pytest collection/import resolution. Until that is repaired, introducing a new runtime dependency into station assignment cannot be safely regression-tested. This increment therefore records the smallest implementable contract without exposing an endpoint.

## Domain distinction

A qualification record is evidence that a worker completed a defined training or holds a credential relevant to a station task. It is not a performance score, proof of current competence, or permission to schedule someone automatically.

A qualification definition contains:
- stable qualification code and version;
- plain-language title and scope;
- issuing/approving authority category (internal training, external credential, or manager-verified evidence);
- whether the qualification is required for a particular station/task under the venue's approved policy;
- configurable validity policy, including whether expiry applies;
- venue applicability and effective dates.

A worker qualification record contains:
- venue membership ID and qualification code/version;
- evidence reference and evidence type, without embedding unnecessary document contents in roster responses;
- issue/verification timestamp, optional expiry date, verifier actor and verification state;
- revision and append-only history of grant, renewal, suspension and revocation events.

Do not infer qualifications from job title, shift history, age, health, nationality, or observed productivity. Do not collect medical fitness records in this domain. If a legally required medical or sensitive credential exists, it belongs in a separately authorized HR process and only a minimal eligibility outcome may be projected to scheduling.

## Station eligibility decision

For a proposed assignment, the server evaluates:
1. active membership in the resolved venue;
2. station and task requirement versions effective at the shift time;
3. a verified qualification matching each required code/version;
4. validity at the actual assignment interval, including expiry during a cross-midnight shift;
5. absence of a suspension/revocation effective at that time.

Return an explicit reason code: `ELIGIBLE`, `MISSING_QUALIFICATION`, `UNVERIFIED_EVIDENCE`, `EXPIRED`, `SUSPENDED`, `REVOKED`, or `POLICY_UNAVAILABLE`. Unknown policy or missing evidence must never be treated as eligible. The response should reveal only the minimum reason needed by the scheduling manager; ordinary roster viewers receive no evidence details.

A qualification gate is advisory to an authorized human scheduler unless a separately validated legal or safety policy explicitly makes a particular qualification mandatory. The system must not silently reject a worker based on an unreviewed rule or create an automatic disciplinary event.

## Transaction and change control

Qualification verification or revocation requires a venue-scoped capability (for example `staff.qualifications.verify`), server-derived actor/venue, expected record revision, and an append-only event. A verifier cannot approve their own uploaded evidence by default. Evidence state and audit event commit atomically. Duplicate idempotent commands return the original result; stale revisions conflict.

Changing a station's required qualification set must create a new policy revision with author, approver, effective-from time and rationale category. Existing shifts are not rewritten. If a new policy makes a future assignment ineligible, flag it for human review and replacement planning; do not auto-cancel shifts or notify staff externally.

## Privacy and employee transparency

- Employee self-service may show their own qualification title, status, expiry and correction route.
- Managers see only station eligibility and the minimum explanation needed for scheduling.
- HR/evidence reviewers have separate access to supporting documents.
- Do not expose evidence attachments, personal contact data, absence status, pay, or unrelated HR notes through roster/dashboard endpoints.
- Provide a correction/appeal workflow for inaccurate records and preserve prior revisions.
- Define retention and deletion of evidence attachments separately from the minimal audit provenance.
- No employee ranking, automated penalty, wage impact, facial recognition, continuous monitoring or inference from camera footage.

## Focused acceptance tests required before code

1. Foreign-venue and unauthenticated callers cannot read or change qualification records.
2. Only the explicit venue-scoped verifier capability can verify, suspend or revoke.
3. Self-verification is denied by default; a manager cannot supply a forged actor or venue.
4. Missing, unverified, expired, suspended and revoked evidence each produce a non-eligible explicit reason.
5. A credential expiring during a cross-midnight assignment is evaluated against the full interval and configured timezone policy.
6. Missing or unknown station policy returns `POLICY_UNAVAILABLE`, never implicit eligibility.
7. Qualification event and state update roll back together on persistence failure.
8. Concurrent verification/revocation commands use revision checks and produce one deterministic event history.
9. Policy revisions do not rewrite existing roster snapshots; future affected assignments are flagged for human review.
10. Employee self-service returns only the employee's own minimal projection; roster viewers cannot access evidence attachments.
11. Correction/appeal preserves original evidence provenance and does not erase audit history.
12. No external communications, payroll effects, attendance changes, mobile punches, or public endpoint are triggered.

## Next dependencies

First restore deterministic pytest collection by fixing one concrete package/import collision at a time; do not use blanket exclusions or global path mutation. Then inspect the actual station assignment and staff qualification stores before implementing this contract. Confirm which qualifications are truly required with venue policy and applicable Belgian/FAVV or other competent-authority guidance; do not hardcode universal credentials or claim this model establishes legal compliance.

## Run outcome and constraints

One new workforce feature contract has been recorded. No executable source or tests changed, and no test pass is claimed. Synthetic data only; €0 additional spend; no real staff evidence, account creation, communications, payroll, payments, deployment, or public API exposure. `main` remains untouched.
