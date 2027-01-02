# 2026-12-16 — employee self-service projection implementation gap

**Milestone:** reconcile the approved profile v1 allowlist with the existing domain-only serializer before wiring a staff portal.
**Scope:** source inspection and implementation gate only. No runtime code or endpoint changed.

## Verified source state

Inspected `develop` at `794104e91cfbae1521ecd174bf3bb447bd33e3b1`.

- `backend/staff_self_service_projection.py` already defines an employee self-service read model.
- `backend/test_staff_self_service_projection.py` and `backend/test_staff_self_service_projection_interval.py` cover own-record filtering, basic principal/venue/staff comparisons, field omissions and timezone-safe shift intervals.
- `docs/workforce/2026-12-16-self-service-profile-projection-allowlist.md` defines a stricter profile v1 contract.
- The latest exact-head Python Actions runs (push #375 and PR #376) both completed **failure**. No green test baseline is established.

## Concrete contract gaps

The existing function is not yet a safe self-service endpoint or a verified principal binding:

1. It accepts `venue_id` and `staff_id` as function arguments and merely compares them with attributes on a caller-supplied `principal`. No inspected code proves that this object is constructed from a verified session and trusted active-membership resolver.
2. It includes `venue_id` in the returned payload, contrary to profile v1's default omission of venue identity.
3. Its profile allowlist currently emits `position` and `station_ids`, while profile v1 specifies `position_label` and `profile_revision`; the latter is absent.
4. It does not prove a unique, active, non-revoked principal-to-staff binding. The membership and invitation policies are domain functions, not evidence of a persistent binding constraint.
5. The function includes upcoming shifts, attendance events and availability requests. Those are separate operational projections and must not be conflated with the minimal profile object; each needs its own authorization and field allowlist.

These are source-level findings, not claims that a live endpoint is exposed.

## Safe implementation sequence

1. Recover the exact-head CI failure and establish a runnable focused test baseline before changing executable code.
2. Verify the authentication/session principal owner and the migration state for legacy `staff_login`; do not infer database migration history from repository files.
3. Implement a forward-only same-venue principal-binding migration only after that preflight, with unique active binding and revocation semantics enforced in the database.
4. Refactor the serializer to accept a server-resolved binding context (not request-supplied IDs), emit only the exact profile v1 keys, and keep operational records in separate projections.
5. Add exact-key allowlist tests, same-venue and cross-venue binding tests, revoked/ambiguous/inactive-link denial tests, and checks that unrelated private fields cannot leak.
6. Keep the route disabled until session, CSRF/origin, authorization, tenant isolation and secret-handling gates are independently green.

## Verification and constraints

- Source files and exact-head workflow metadata were inspected remotely.
- No local checkout or executable Python environment was available; no tests are claimed as run in this milestone.
- Exact-head CI is red; the failure details have not been independently diagnosed here.
- Synthetic data only. No real staff records, invitations, communications, payroll, public endpoint, deployment, paid service or external account.
- `main` remains unchanged; no deployment or release integration is authorized.

**Next dependency:** diagnose the failing Python Actions job and establish the authoritative session-principal and migration-state evidence.