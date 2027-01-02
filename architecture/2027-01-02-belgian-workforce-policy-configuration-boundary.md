# Belgian workforce policy configuration boundary — 2027-01-02

## Purpose

Define the policy boundary for HORECA workforce scheduling and later labour-cost features. This is a product/architecture guardrail, not legal advice and not a statement that one working-time rule applies to every hospitality worker or venue.

## Verified public references reviewed on 2027-01-02

- Belgian FPS Employment, **Working time and rest periods**: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=39869
  - Describes the general framework under the Labour Act of 16 March 1971, including normal daily and weekly limits and the relevance of the applicable joint committee.
- Belgian FPS Employment, **Part-time work**: https://werk.belgie.be/nl/themas/arbeidsreglementering/deeltijdse-arbeid
  - Describes the general minimum duration of a work performance and the possibility of derogations by Royal Decree or collective agreement.
- Belgian Social Security, **Horeca overtime — administrative instructions 2026/4**: https://www.socialsecurity.be/employer/instructions/dmfa/nl/latest/instructions/salary/salary_exclusions/overtime_horeca.html
  - Describes 2026 changes to voluntary and non-recoverable overtime arrangements in the hospitality sector.

These sources are not a complete determination of a particular employee's rules. Applicable joint committee, worker category, contract, work regulations, valid collective agreements, derogations, effective dates and the establishment's circumstances must be confirmed by a qualified Belgian payroll/legal professional before enabling legal-limit alerts, overtime calculations or payroll exports.

## Architecture decision

Do not encode a single global set of Belgian working-time limits in roster validation. Introduce a versioned, venue-assigned workforce policy profile before automated compliance calculations are enabled.

A policy profile should carry:

- `policy_id`, `version`, `business_id`, `venue_id`, and an explicit applicability scope;
- applicable joint committee / sub-sector and worker-category selectors, with an explicit unresolved state;
- effective-from and effective-until dates, source references, reviewer, approval timestamp and review status;
- configurable daily/weekly limits, reference-period rules, rest intervals, break rules, part-time minimums, night-work constraints and overtime categories only where verified;
- the legal/contractual basis for each configured rule and any approved derogation, including its scope and expiry;
- an explicit `not_configured` / `needs_qualified_review` state that suppresses compliance conclusions rather than treating missing rules as zero or as a pass.

The system must distinguish:
1. statutory/general defaults;
2. sectoral collective-agreement rules;
3. company work-regulation provisions;
4. individual contract terms; and
5. approved exceptions/derogations.

Do not infer a worker's applicable regime from job title, venue name, nationality, schedule pattern or historical hours. The policy resolver must return the exact rule version and evidence used, or a non-conclusive status.

## Safe product behaviour

- Roster creation may display factual scheduled hours and conflicts without claiming legal compliance when the policy profile is incomplete.
- Alerts are advisory and explain the rule source, effective dates and inputs; a manager must review exceptions.
- Do not automatically reject a shift, impose a penalty, reduce pay, classify a worker as non-compliant or generate payroll output from an unverified profile.
- Preserve employee-visible schedules, actual kiosk punch events, break events, corrections and appeal history separately from policy evaluation.
- Health/absence details are not part of this policy profile. Store only the minimum absence status/date information in the separately authorized absence domain.
- Policy changes are versioned and do not silently rewrite past schedule or attendance assessments. Historical assessments retain the exact policy version used.
- Keep all calculations deterministic, timezone-aware and reproducible; use the venue timezone and explicit reference-period boundaries.

## Acceptance criteria for implementation

1. An unknown or incomplete policy profile produces `needs_qualified_review`, never a compliance pass.
2. A profile effective after a shift date cannot be applied retroactively to that shift.
3. Two worker categories at the same venue can resolve to different approved policy profiles.
4. A documented derogation is scoped to its legal basis, worker/venue category and effective dates; expired derogations are not applied.
5. The assessment response records the policy version and source identifiers.
6. No policy assessment writes employee penalties, pay deductions or disciplinary outcomes.
7. Cross-venue policy reads and writes fail closed under the existing venue RBAC boundary.

## Implementation update — 2027-01-02

The first pure-Python resolution slice is now implemented in `backend/workforce_policy_resolution.py`. It selects only one explicitly approved, effective-dated profile matching the exact business, venue and worker category. It returns the policy version and source identifiers, and returns `needs_qualified_review` for missing, unapproved, unproven or overlapping profiles. It does not evaluate statutory limits or calculate pay.

Focused synthetic tests are in `backend/test_workforce_policy_resolution.py` (9 tests). Local command `python -m unittest -v` passed all 9 tests. The GitHub Actions Python workflow for commit `d48ac59973d99f552a5a91ed66a3c414d9fc3716` failed during repository-wide pytest collection with 67 pre-existing import/collection errors across other test modules; the new focused test module was not listed among collection errors. Do not treat the repository CI gate as passed.

## Next dependency

Add a minimal versioned policy-profile persistence schema with venue/business composite constraints and immutable approval provenance. Then integrate the resolver with a trusted manager-authorized service that derives tenant scope from authenticated server state. No HTTP endpoint, legal compliance calculation, payroll export, automatic shift rejection, employee penalty or pay deduction is enabled by this slice.
