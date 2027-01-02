# HORECA first-release checkpoint — 15 December 2026

## Scope and evidence boundary

This is a checkpoint of the GitHub develop branch, not a production-readiness declaration. The following files were fetched directly from develop:

- README.md (blob 6f0d366cc723103361d4e4890a560784d560f726)
- horeca_ops/__init__.py (blob 86956d07122bfa8e0abfedd32d258393599df61c)
- horeca_ops/operational_stats.py (blob f6c91aa0f437fe98e2aa5f5308bcce0dc97be3e5)
- tests/test_operational_stats.py (blob d368b9036839dc1e1a54f63732f2258c0e098580)

This checkpoint does not claim a complete repository inventory, local test execution, CI success, authenticated HTTP integration, or deployment verification.

## Verified implementation slice

The inspected Python operational-statistics module provides framework-neutral aggregation for a venue-labelled snapshot. It distinguishes unavailable values (None) from explicit zero, keeps captured sales in integer cents, requires timezone-aware generation/source timestamps, rejects future source timestamps and invalid freshness thresholds, and can mark data stale when a caller supplies a threshold. Actual clocked-in staff is a separate input from scheduled staff; scheduled shifts are not used to infer attendance.

The inspected focused test file contains cases for those semantics, including zero versus unavailable, scheduled versus clocked-in, integer cents, timezone awareness, stale/fresh boundaries and invalid inputs. These tests were inspected but NOT executed in this checkpoint.

## Release blockers

1. No verified authenticated Python HTTP boundary in the inspected evidence. The README explicitly says this KPI slice is framework-neutral and exposes no public HTTP endpoint. Authentication, RBAC, server-derived venue resolution and live source adapters remain release-gated.
2. No verified authoritative live KPI sources. Do not present synthetic or missing data as live; sales must mean captured/settled revenue rather than order value.
3. Roster lifecycle is not verified here. Manager-authorized weekly reads, revision-checked create/edit/publish, overlap/conflict handling and audit provenance still require source inspection and focused tests before release.
4. No release-wide test/secret/dependency audit was run. The current evidence is insufficient to attest reproducible builds, full regression status or secret hygiene.
5. No deployment. €0 spending remains mandatory. No host has been verified here as genuinely free, non-metered, requiring no card and having no credible surprise-billing path. No backend may be exposed publicly before authentication, CSRF, tenant isolation, authorization, secret hygiene and relevant tests are verified.

## Next dependencies

- Inspect the complete current develop tree and recent commits, then verify the weekly roster implementation and its authorization/revision tests.
- Complete a server-authenticated, server-venue-resolved Python API boundary before connecting manager views to operational data.
- Add source adapters only for independently verified domain records; preserve unavailable/stale/empty distinctions and trustworthy timestamps.
- Coordinate the separate React work through versioned contracts; do not duplicate its UI implementation.
- Continue workforce foundations (fictional identities, role grants, shift lifecycle, kiosk-only punch/break events and employee own-record access) and food-safety/SOP evidence workflows as distinct backlog items.
- Keep payment, supplier, notification, camera and external integration paths mocked/offline.

## Status

NOT RELEASE-READY. This checkpoint records a narrow inspected source slice and explicit blockers. It does not authorize production data, real transactions, external communications, account creation, paid services or deployment.