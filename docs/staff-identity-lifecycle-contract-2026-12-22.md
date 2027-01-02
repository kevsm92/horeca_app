# Staff identity and lifecycle contract (2026-12-22)

Status: design increment only. The currently reachable `develop` branch exposes a README, but the repository source tree and executable staff implementation could not be verified in this run. This contract is deliberately framework-neutral and is not an assertion that endpoints or persistence exist.

## Scope

Define the venue-scoped staff identity boundary needed before onboarding/offboarding and employee self-service. This increment does not implement login, payroll, scheduling, clocking, or a public API.

## Identity model

A staff membership is the association between a person record and one venue:

- `staff_id`: opaque, stable identifier; never derived from email.
- `venue_id`: server-owned tenant key, never accepted as authority from a request body.
- `display_name`: fictional in development fixtures; avoid collecting legal names until approved.
- `login_subject`: nullable external/local authentication subject, unique within the identity provider namespace; never store plaintext passwords here.
- `membership_status`: `invited`, `active`, `suspended`, or `offboarded`.
- `created_at`, `updated_at`: UTC instants.
- `status_changed_at`, `status_changed_by`: provenance for lifecycle changes.

Keep authentication credentials/session material separate from the staff profile. Do not use email as the primary key or expose whether an email belongs to another venue.

## Invariants

1. Every membership belongs to exactly one venue; all reads and writes are scoped using the authenticated principal's server-resolved venue membership.
2. A person may have separate memberships at separate venues. Cross-venue lookup is denied by default.
3. Only an authorized venue manager may invite, suspend, reactivate, or offboard another member; a staff member may read only their own permitted profile fields.
4. Offboarding revokes venue membership access and active sessions before any subsequent request is authorized. Historical operational records remain attributable but do not grant access.
5. Lifecycle changes are append-only audit events containing actor, venue, target staff ID, prior/new status, timestamp, and reason code. Do not permit caller-supplied timestamps or actor IDs.
6. Re-activation is an explicit manager action; it must not silently restore old sessions or privileged role grants.
7. No staff presence, performance, health diagnosis, disciplinary score, or payroll value is inferred or stored by this identity contract.

## Authorization matrix

| Action | Staff self | Venue manager | Other venue |
|---|---:|---:|---:|
| Read own basic profile | Allow | Allow within venue | Deny |
| Read another member's profile | Deny | Allow, minimum fields | Deny |
| Invite / suspend / offboard | Deny | Allow, audited | Deny |
| Change own venue/role | Deny | Explicit separate grant workflow | Deny |
| Read credentials or session secrets | Deny | Deny | Deny |

Role grants are intentionally separate from membership status. A manager role must be checked on every privileged operation, not trusted from client-provided profile fields.

## Minimal acceptance tests required before implementation is exposed

- A principal from venue A cannot read, mutate, enumerate, or infer membership in venue B (including by changing path/query/body IDs).
- A staff principal cannot invite, suspend, offboard, or alter role grants.
- A manager can change lifecycle state only for a membership in the manager's resolved venue.
- Offboarding invalidates active sessions; a previously valid session is denied on its next protected request.
- Audit events are written in the same transaction as lifecycle changes; failed writes leave neither partial status changes nor orphan audit events.
- Caller-supplied `venue_id`, `actor_id`, and lifecycle timestamps are ignored or rejected.
- Re-activation does not restore prior sessions or elevated grants.
- Error responses do not disclose cross-tenant record existence.

## Dependencies / release gates

- Verify the actual Python HTTP framework and persistence layer before mapping this contract to code.
- Establish authenticated principal and server-side venue resolution; no public endpoint until session, CSRF/origin, RBAC, secret hygiene, and tenant-isolation tests pass.
- Define retention/deletion treatment for profile data separately from immutable operational attribution, with Belgian GDPR review.
- Use only synthetic fixtures. No invitations, email, external identity provider, or real staff data in this milestone.

## Backlog

- Pending: inspect/recover the complete `develop` source tree and prior sprint artifacts; this run could only verify README content.
- Pending: implement transactional membership persistence and manager lifecycle service in the verified Python stack.
- Pending: add authenticated self-profile read after the security gates above.
