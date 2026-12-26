# Workforce role-grant lifecycle — 2026-12-22

Status: design-only increment pending source/API verification. No permission is granted by this document.

## Narrow scope

Define safe grant, revoke and expiry semantics for venue-scoped operational roles. This addresses onboarding/offboarding access lifecycle without implementing identity login or changing the roster.

## Grant record

- opaque `grant_id`;
- server-derived `venue_id`;
- target `staff_id`;
- controlled `role_code` and explicit permission-set version;
- `granted_by`, `granted_at`, optional `expires_at`;
- nullable `revoked_by`, `revoked_at`, and controlled revocation reason;
- monotonic `revision`.

A grant is active only when it is not revoked, its expiry is in the future, the staff membership is active, and the role/permission-set version remains enabled. Do not silently widen existing grants when a role definition changes.

## Lifecycle rules

1. Only a venue owner or explicitly authorized access administrator may grant/revoke roles in that venue.
2. A grant target must have an active staff membership in the same venue.
3. Grant and revoke operations require expected revision and append an audit event atomically.
4. Revocation takes effect immediately for subsequent authorization checks; cached authorization must be invalidated or bounded by a documented short TTL.
5. Offboarding deactivates membership and revokes all active grants in one transaction. Historical records remain immutable.
6. Expiry is evaluated server-side on every authorization decision; a background job is not required for correctness.
7. No self-grant, cross-venue grant, wildcard permission, or role escalation through client-supplied permission arrays.
8. Emergency access is out of scope; do not add a bypass path.

## Minimal acceptance tests

- Venue A administrator cannot grant a role in venue B.
- Staff cannot grant themselves a manager/owner role.
- Inactive or offboarded staff cannot receive or exercise grants.
- Revocation blocks the next protected operation and preserves the audit event.
- Expired grants are denied even if no expiry worker has run.
- Stale revision conflicts without partial mutation.
- Concurrent revoke/grant cannot resurrect a revoked grant.
- Role-definition version change does not silently expand existing permission.
- Offboarding revokes active grants transactionally; injected failure rolls back the full operation.
- Authorization derives tenant and permissions from trusted server records, never request JSON.

## Dependencies and release gate

Requires verified staff membership, authenticated principal/session, manager/owner RBAC, transactional persistence and audit log. Before any route is exposed, verify authentication, CSRF/origin defense, tenant isolation, route authorization, session revocation and secret hygiene. Use fictional staff only. No public deployment, external identity provider, paid service, payroll action or staff communications. Belgian employment/GDPR review must determine transparency and retention before real workforce use.
