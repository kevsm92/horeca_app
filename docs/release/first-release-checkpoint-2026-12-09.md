# HORECA first-release checkpoint — 2026-12-09

## Scope and evidence

This is a repository-state checkpoint, not a release approval. The inspected `develop` README describes HORECA as a development repository and explicitly says the initial repository commit did not recover historical sprint ZIPs. It also describes a framework-neutral `horeca_ops` KPI slice that is not exposed as a public HTTP endpoint; authentication, RBAC, venue resolution and live source adapters remain release-gated.

The only commit returned by the repository's recent-commit search in this inspection was:
- `46115441ddb73212178a6d24f5e5cf832485b3e7` — repository initialization (2026-11-10).

GitHub branch discovery confirmed `develop` and `main` exist. Issue #4 remains open and defines the manager dashboard/weekly roster acceptance slices. Issue #5 remains open and defines recent-sales/top-10 dashboard widgets; these require a trusted completed-sales source and stable product identifiers.

## Release decision

**Not release-ready; remain local/offline.** No public backend or deployment is authorized by this checkpoint. The README itself records that the KPI slice has no public HTTP endpoint and that its security/source adapters remain gated. This inspection did not establish a reproducible application test command, a complete source tree, verified authentication/CSRF/tenant-isolation controls, or a zero-cost hosting option with no card or credible surprise-bill path.

## Verified versus unverified

| Area | Evidence-based status |
|---|---|
| Repository branch policy | `develop` and `main` branches found; `develop` is the sprint target. |
| Manager KPI domain | README describes a framework-neutral slice; implementation and tests were not independently inspected in this run. |
| Weekly roster | Issue #4 specifies requirements; no verified implementation/test evidence was available from the inspected files. |
| Sales widgets | Issue #5 is an open feature specification; authoritative completed-sales source is a dependency. |
| Python HTTP API and React integration | Not established by the files inspected in this run. |
| Authentication, CSRF, RBAC and tenant isolation | Not verified to release standard. |
| Payments and external integrations | Must remain mock-only; no activation or transactions. |
| Deployment | Not performed. No hosting provider/account was evaluated or created. |

## Required release gates

1. Recover and inspect the actual current Python and React source tree on `develop`; do not infer code from old ZIPs or issue descriptions.
2. Run the repository's documented test/build commands in a reproducible environment and record exact commands and results.
3. Verify authenticated server-derived venue context, role authorization, CSRF/origin defenses, session revocation, secret hygiene and negative cross-venue tests before any HTTP exposure.
4. Verify roster revision/conflict behaviour and distinguish scheduled shifts from actual kiosk clock-in events.
5. Establish authoritative operational data sources and timestamps. Represent missing/unavailable separately from zero; do not fabricate sales or live metrics.
6. Verify accessibility, privacy/retention, synthetic-only fixtures and absence of secrets/production data.
7. Evaluate hosting only against the €0 requirement: no card, no paid trial, no metered usage and no credible surprise-billing route. Otherwise stay offline.

## Deferred feature dependencies

- Issue #4: finish independently verified roster and operational KPI slices, then secure API integration.
- Issue #5: implement manager-scoped persistent widget preferences and omission of disabled widgets only after the actual backend/storage layout is verified; do not fabricate sales data.
- Workforce roadmap: continue venue-scoped staff identity, shifts, kiosk attendance, breaks, corrections and employee access; no mobile punches or intrusive monitoring.
- Food-safety/SOP and fixed-fridge-camera modules remain mandatory roadmap work, with synthetic fixtures and human verification; no real camera feeds or legal-certification claims.

## Integrity note

This document records only what was visible during this checkpoint. It does not claim that tests passed, that the full source was recovered, or that deployment is safe. `main` is not a sprint destination and must remain unchanged pending reviewed integration.
