# 2026-12-16 17:00 — workforce principal-binding implementation gate

**Bounded milestone:** decide whether the staff-principal binding can safely move from design into persistence code.

## Verified baseline

- `develop` head at inspection: `e956ba1bf788fc0f7a4087922705bb168deead9d`.
- `main` head at inspection: `46115441ddb73212178a6d24f5e5cf832485b3e7`.
- The current staff identity/access contract separates employment identity, authenticated principal, and venue role grant.
- The current credential-separation review identifies the legacy `staff_login.password_hash` migration and explicitly requires checking whether it has been applied before any forward migration.
- The latest `develop` Python Actions run for this exact head (run 370, started 2026-12-16 15:04:42Z) concluded **failure**. Both reported `python-tests` check runs are completed with conclusion `failure`; no green current-head suite is established.

## Decision

Do not implement or replay a principal-binding migration in this increment. The connected repository view does not expose database migration state, and the exact-head CI gate is red. Guessing whether `staff_login` was applied risks either rewriting migration history or applying an unsafe conversion. Adding an HTTP route would also be premature: the verified contract requires a real session principal, server-derived venue context, object-level permission checks, and same-venue database constraints.

## Unblocking sequence

1. Recover the exact-head Python CI failure details and restore a green focused test baseline.
2. Inspect the actual authentication/session owner and its principal identifier contract; do not introduce a parallel credential store.
3. Establish whether the dated staff-login migration has been applied to any persistent database. If unknown, treat it as potentially applied.
4. Implement a forward-only `staff_principal_binding` migration with a composite same-venue foreign key and uniqueness for active bindings; preserve historical migration files.
5. Add transaction tests for cross-venue rejection, duplicate active binding, revocation, offboarding, and credential-field exclusion from staff projections.
6. Only then consider authenticated self-service routes, after CSRF, session revocation, authorization and tenant-isolation gates pass.

## Safety and scope

Synthetic data only. No credential values, staff contact details, real employee records, external invitations, notifications, payroll, or public endpoints. No paid services or deployment. This is an engineering gate, not a legal compliance determination.

## Verification

This increment records verified remote metadata and source review only. No local test command or migration execution was available, so no test pass is claimed. No schema or runtime behavior was changed.
