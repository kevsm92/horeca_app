# Staff self-service profile projection — field allowlist (2026-12-16)

**Scope:** one privacy-boundary increment for workforce foundations.  
**Status:** design contract only; no route or serializer implementation is claimed.  
**Data:** fictional fixtures only.

## Purpose

Define the smallest profile representation that a staff member may read about themselves, independently of manager directory and HR records. This prevents a future employee portal from accidentally serializing an entire staff, principal, role-grant, or payroll row.

## Self-service projection v1

The response may contain only:

- `staff_id`: opaque identifier for the signed-in member's linked staff record.
- `display_name`: operational display name.
- `position_label`: optional venue-defined current position label.
- `employment_status`: coarse operational state needed to explain access availability (active, suspended, offboarded).
- `profile_revision`: positive integer used for optimistic concurrency on a future correction request.

No venue identifier is returned by default; the active venue is server context, not a client-selected identity attribute. If the UI needs a venue label, obtain a separately authorized, non-sensitive venue projection.

## Explicitly excluded

Never include in this projection:

- password hashes, authentication subject, session IDs, access/refresh tokens, invitation secrets, recovery codes;
- role-grant history, manager notes, internal access decisions, audit payloads;
- national identifiers, date of birth, home address, private phone/email, bank/payment details;
- sickness diagnosis, medical certificates, absence narratives, payroll rates, estimated wages, deductions;
- other staff records, roster-wide data, or cross-venue membership information.

A field being present in a database row does not make it safe to serialize.

## Binding and authorization rules

1. Authenticate from the server-verified session; never accept a principal or staff ID as proof of identity.
2. Resolve the active venue from trusted membership context.
3. Resolve exactly one active staff link for that principal and venue. Missing, revoked, ambiguous, suspended, or offboarded links fail closed.
4. Fetch the staff record using both the resolved venue and linked staff ID in the database predicate.
5. Construct the response field-by-field from the allowlist. Do not use generic ORM/dataclass serialization or dictionary spreading.
6. Apply the same allowlist to logs, caches, exports, and error diagnostics; do not log full rows.
7. A correction request is a separate command with an expected profile revision and manager review where required. A read projection never grants permission to mutate identity or employment state.

## Error and enumeration behavior

Unauthenticated, unlinked, revoked, cross-venue, and unavailable profiles must not disclose whether a guessed staff ID exists. Return a consistent non-enumerating denial. Do not fall back to a directory lookup or accept a caller-supplied venue to repair missing context.

## Focused acceptance tests before implementation

- Projection contains exactly the v1 allowlisted keys and no additional database fields.
- A linked staff principal can read only its own profile.
- A valid staff ID from another venue produces the same denial shape as an unknown ID.
- Missing, ambiguous, revoked, suspended, and offboarded bindings fail closed.
- Credentials, private contact data, health data, pay data, and role-grant details are absent from response and logs.
- Changing unrelated columns in the source row cannot change the serialized key set.
- Profile revision is preserved as an integer and is not accepted from the request as an authoritative value.

## Implementation dependency

The repository's workforce identity documents require a verified principal-to-staff binding and server-derived venue context. The connected repository view exposes the domain and design tree but did not provide a complete executable checkout or a runnable test environment in this session. Implement this projection only after confirming the actual principal resolver, staff-link schema, and test harness on `develop`; then add a serializer-level allowlist test and a cross-venue negative test before any endpoint is exposed.

## Safety and cost

No public endpoint, real staff information, external identity provider, credentials, notifications, payroll processing, or additional spending. This is not a statement of GDPR or Belgian employment-law compliance.
