# Workforce foundation: identity and employment-data boundary

Status: design contract only; no staff identity endpoint or persistence is asserted by this document.
Date: 2026-12-10
Target: `develop`

## Scope of this increment

Define the minimum safe boundary for venue-scoped staff identities before adding self-service login, onboarding, shifts, punches, or employee records. This is deliberately separate from the operational KPI slice described in the repository README. It does not claim that a secure HTTP application, session middleware, or staff database has been verified.

## Identity and tenancy

- A staff identity has an immutable internal identifier and belongs to exactly one venue in this initial model. Cross-venue employment, if later required, must be represented explicitly through separate venue memberships; never infer it from a shared email address.
- Authentication subject, staff profile, and venue membership are separate concepts. A profile is not proof of authentication.
- Resolve the active venue and staff membership from the authenticated server-side principal. Never accept a client-supplied venue ID as an authorization decision.
- Deny by default when the principal, membership, venue status, or required role grant is missing, revoked, or ambiguous.
- Do not expose staff enumeration, private contact details, absence information, or employment terms through manager operational-statistics reads.

## Minimal fictional staff profile

Allowed initial fields: opaque staff ID, venue membership ID, display name, active/inactive lifecycle state, position label, and optional station assignment reference. Use synthetic values in development fixtures.

Keep authentication credentials outside the profile record and store only a password hash if password authentication is later selected. Prefer an established framework password/session mechanism over custom cryptography. Never store plaintext passwords, session tokens, or recovery secrets in profile rows or logs.

Do not collect date of birth, home address, national identifier, bank details, medical diagnosis, or emergency contact in this foundation. Absence workflows should later record only the minimum status and dates needed, with a separately authorized HR boundary.

## Lifecycle and audit

Onboarding creates a pending membership; access is granted only after an authorized manager activates it. Offboarding revokes venue membership and active sessions. Historical shift and punch records must retain their provenance without retaining active access.

Record append-only audit events for activation, deactivation, role-grant changes, and session revocation: actor ID, venue ID, subject ID, event type, UTC timestamp, and correlation ID. Do not log credentials or unnecessary personal data. Corrections must be additive, attributable, and reviewable rather than silently rewriting history.

## Authorization baseline

- Employee: read own permitted profile and own future workforce records.
- Shift manager: manage roster and station assignments only within the manager's authorized venue.
- Venue owner/authorized HR role: manage membership lifecycle and privileged employment fields.
- System/operator access: no implicit right to view employee HR data.

These are product-level starting roles, not a claim of Belgian legal sufficiency. Enforce each permission server-side and test cross-venue and self/other-record denial.

## Required tests before an endpoint is exposed

1. Unauthenticated requests are denied.
2. A principal without active venue membership is denied.
3. Venue A manager cannot read, mutate, or enumerate Venue B staff by changing IDs.
4. Employee can read own permitted profile but cannot read another employee's private fields.
5. Revoked membership and revoked sessions cease to authorize access.
6. Offboarding preserves historical attribution while blocking subsequent access.
7. Audit records omit credentials, tokens, diagnosis, and unrelated personal data.

## Explicit non-goals and release gates

No public endpoint, real staff import, employee self-registration, payroll export, absence diagnosis, mobile punch capability, continuous location/behaviour monitoring, automated discipline, or external identity provider is introduced here. Before implementation is exposed, inspect the actual Python HTTP framework and session/CSRF controls on `develop`, then implement the contract in the existing Python runtime with focused authorization and venue-isolation tests.

Belgian working-time rules, applicable horeca collective agreements, work regulations, GDPR lawful basis/transparency/retention, and employee correction/appeal rights require current, qualified review before enabling employment decisions or privileged HR processing. This document is an engineering boundary, not legal advice or a compliance certification.
