# HORECA first-release checkpoint — 2026-12-15

## Scope and evidence boundary

This checkpoint records only facts verified from the remote `develop` branch and open product issues on 2026-12-15. It is not a release approval and does not infer implementation from historical sprint reports or ZIP files.

Verified repository facts:
- `README.md` on `develop` documents `main` as the reviewed integration baseline and `develop` as the ongoing implementation branch.
- The same README says the operational KPI slice is framework-neutral, distinguishes explicit zero from unavailable source data, and counts actual clock-in records separately from scheduled staff.
- The README explicitly says there is no public HTTP endpoint for that slice; authentication, RBAC, venue resolution and live source adapters remain release-gated.
- The README says historical sprint ZIP archives are not included in the initial repository commit and must be independently verified before integration.
- Issue #4 remains open. Its acceptance criteria require trustworthy source timestamps, explicit unavailable/stale/forbidden/empty states, manager-authorized roster operations, server-side revisions, venue isolation and focused contract/security tests.
- Issue #5 remains open. Its sales widgets depend on an authoritative completed-sales source; absent that source, only configuration/contract work is safe and demo data must not be presented as live.

## Release gate assessment

| Gate | Evidence available | Status |
|---|---|---|
| Reproducible source baseline | Remote `develop` README retrieved; implementation tree not yet independently enumerated | Partial |
| Authenticated Python HTTP API | README explicitly says no public HTTP endpoint for KPI slice | Blocked |
| Session, CSRF and revocation | No verified implementation evidence in this checkpoint | Unverified |
| Server-derived venue isolation and RBAC | Listed as release-gated in README | Blocked |
| Secret hygiene and dependency review | No source tree/test inventory verified | Unverified |
| Manager roster conflict/revision handling | Required by issue #4; no implementation evidence established here | Unverified |
| Trusted operational and completed-sales sources | KPI source adapters remain release-gated; issue #5 says completed-sales source is a dependency | Blocked |
| Automated test suite and CI | No test inventory or passing CI run verified | Unverified |
| Synthetic-only data assurance | Policy is documented; repository-wide scan not possible from the files inspected | Partial |
| Zero-cost deployment assurance | No hosting provider or billing terms verified | Not approved |

## Decision

**Do not deploy and do not expose a public backend.** The evidence is insufficient to establish authentication, CSRF protection, authorization, tenant isolation, secret hygiene, test coverage, or a genuinely non-metered hosting path without card or surprise-billing risk. Keep development local/offline or in the private repository. Do not create a public demo as a substitute for these missing backend gates.

No payment provider, external integration, customer communication, supplier order, production data, or paid service is authorized by this checkpoint.

## Immediate dependencies

1. Enumerate and retrieve the actual `develop` source tree, including Python package, tests, migrations, dependency lock/manifest and CI workflows.
2. Run the repository's documented test/build commands in a reproducible environment and record exact output.
3. Verify the manager roster and KPI implementation against issue #4, including authorization, venue isolation, revision conflicts, actual-vs-scheduled attendance and unavailable-data semantics.
4. Establish and test session/CSRF/origin controls before any HTTP exposure.
5. Verify the authoritative completed-sale model before implementing issue #5 aggregations; never synthesize sales to fill gaps.
6. Reassess deployment only after all security gates and hosting cost terms are independently verified.

## Provenance

- Assessment date: 2026-12-15
- Intended branch: `develop`
- Data: repository documentation and GitHub issue metadata only; no production data.
- This document is an internal engineering checkpoint, not a compliance certificate, security audit, or deployment authorization.
