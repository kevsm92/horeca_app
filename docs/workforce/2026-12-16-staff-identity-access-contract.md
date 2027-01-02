# Staff identity and venue-scoped role-grant contract

**Milestone:** 2026-12-16 — workforce foundations  
**Status:** architecture increment; no application implementation was available to extend in this checkout.

## Scope

Define the minimum identity/access boundary needed before staff self-service, roster editing, clock events, or HR records are exposed. This document does not claim that authentication or RBAC is implemented.

## Domain boundary

Keep three concepts separate:

- **Staff member:** venue-owned employment/person record, addressed by an opaque `staff_id`. It is not a login credential.
- **Principal:** authenticated account subject, addressed by an opaque `principal_id`. Authentication proves the principal only.
- **Venue role grant:** authorization edge from principal to venue, with a constrained role and lifecycle. A staff link is optional and must be explicitly verified.

A principal may have grants in multiple venues. A staff member belongs to exactly one venue in this initial model. Never infer venue membership from a request body, URL parameter, email domain, staff ID, or client-side selection.

## Minimum records

| Record | Required fields | Invariants |
|---|---|---|
| `staff_member` | `staff_id`, `venue_id`, `display_name`, `employment_status`, `created_at`, `updated_at` | Venue-owned; synthetic fixtures only until privacy approval. No diagnosis or unnecessary personal data. |
| `principal` | `principal_id`, `auth_subject`, `status`, `created_at` | `auth_subject` is unique; credentials remain with the authentication subsystem, never in staff rows. |
| `venue_role_grant` | `grant_id`, `venue_id`, `principal_id`, `role`, `staff_id` nullable, `valid_from`, `revoked_at`, `granted_by` | Role is allow-listed; staff link, when present, must reference a staff member in the same venue. Revocation is explicit and auditable. |
| `access_audit_event` | `event_id`, `venue_id`, `actor_principal_id`, `action`, `target_type`, `target_id`, `occurred_at`, `reason` | Append-only provenance; do not log secrets or sensitive payloads. |

Initial roles should be narrowly defined: `venue_manager`, `shift_manager`, `staff_member`. HR-sensitive permissions are deliberately excluded pending a separately reviewed permission matrix and Belgian employment/GDPR assessment. Do not treat role names as a substitute for per-action authorization.

## Request authorization contract

1. Authenticate the request and obtain the principal from the verified server-side session/token.
2. Resolve the active venue from a server-controlled membership context; reject absent or ambiguous context.
3. Load a non-revoked grant for that principal and venue at the current instant.
4. Authorize the requested action against an explicit permission, not a UI visibility rule.
5. For staff-self-service actions, additionally require the target `staff_id` to equal the staff link on the active grant. Managers may access other staff only under a separately enumerated manager permission.
6. Apply venue predicates in the database query itself. Never fetch globally and filter only in application/UI code.
7. Record grant creation/revocation and privileged access in the append-only audit stream.

Fail closed on missing principal, missing/expired/revoked grant, invalid staff link, cross-venue reference, or unresolved venue. Return non-enumerating errors for inaccessible records.

## Lifecycle and safety

- Onboarding creates a staff record independently of account activation; linking a principal requires an authorized, auditable action.
- Offboarding disables the staff record and revokes all venue grants in one transaction. Historical shift/punch records remain attributable and are not rewritten.
- Role changes create/revoke grant history; do not overwrite the provenance of prior grants.
- Staff may read only their own permitted records. Managers receive only operational fields required for their duties.
- Absence data must be limited to dates/status; no diagnosis. No automated penalties, wage deductions, employee scores, or surveillance.
- No mobile punch flow is introduced; time capture remains within the approved kiosk-only boundary.
- Use fictional identities and local/mock authentication during development. Do not enable public endpoints or production identity data.

## Focused acceptance tests required before implementation is considered safe

- A principal with no grant cannot read any staff record.
- A grant for venue A cannot read or mutate venue B, even when a valid B `staff_id` is supplied.
- A staff grant can read its linked staff record but cannot read another staff member.
- A manager permission permits only explicitly authorized operational staff fields.
- Revoked and not-yet-valid grants are denied.
- A staff-to-grant link across venues is rejected by a database constraint or transaction invariant.
- Offboarding revokes access atomically while preserving historical attribution.
- Missing/ambiguous venue context fails closed.
- Audit events contain actor, venue, action and timestamp but no credentials or unnecessary personal data.

## Dependencies and next increment

Before coding: inspect/recover the actual Python application and schema on `develop`; identify the existing authentication/session boundary and venue resolver; then implement the smallest persistence layer and tests against those real interfaces. Next workforce increment: venue-scoped staff-member persistence with same-venue constraints. Do not add a public route until session authentication, CSRF, route authorization, tenant isolation, secret hygiene and negative tests are verified.

## Delivery limitations

The reachable `develop` branch currently exposes a README describing a framework-neutral operational KPI slice and explicitly says no public HTTP endpoint is exposed. The source files, migrations, test suite and prior sprint archives were not discoverable through the connected repository view in this run. This milestone is therefore a versioned contract only; no code or tests are claimed.
