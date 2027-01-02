# Employee profile correction requests — 2026-12-16

Status: bounded domain contract; not an enabled HTTP feature.

## Purpose
Let an employee flag an inaccurate, non-privileged operational profile field without granting direct write access to manager-controlled identity, role, employment, payroll or credential records. This is a fairness and data-quality workflow, not an HR disciplinary signal.

## In-scope fields
Initially allowlist only display name and station/position preference corrections. Changes to legal identity, employment status, contractual terms, pay, absence/health, role grants, venue membership, login identifiers and credentials are excluded and require their separately authorized workflows. Do not accept arbitrary field names or arbitrary JSON patches.

## Request lifecycle
`submitted -> approved | rejected | withdrawn`

- Employee creates a request against their own staff identity and venue membership, using server-derived principal context.
- Request contains one allowlisted field, proposed value, short employee explanation, opaque request ID, created timestamp and expected profile revision.
- Manager with the dedicated `staff.profile_correction.review` capability may approve or reject only within the same venue. Rejection requires a neutral reason category; free-text notes are optional and must not solicit sensitive details.
- Employee may withdraw only their own pending request.
- Approval rechecks the expected profile revision and field-specific validation, then applies the change and appends the decision event atomically. A stale revision yields conflict; the reviewer must inspect the current value and request a fresh submission rather than silently rebasing.
- Requests and decision events are append-only. A later correction creates a new request; no historical event is rewritten.

## Authorization and privacy
- Deny by default; UI visibility is not authorization.
- Employee identity, venue and actor come from the authenticated server-side principal, never request JSON.
- Manager review requires a venue-scoped capability; cross-venue IDs return a non-disclosing denial.
- No manager can approve their own employee request unless an independently approved separation-of-duties policy explicitly permits it; default is deny.
- Do not expose private manager notes, other employees' requests, credential data, pay, health/absence details or unrelated profile fields in the employee projection.
- No external email/SMS, payroll export, automated scoring or adverse employment action is triggered.

## Persistence invariants
- Store request, decision, profile revision increment and audit event in one database transaction.
- Unique request ID/idempotency key prevents duplicate submission or decision effects.
- Decision is conditional on `status='submitted'` and matching expected profile revision.
- Keep actor membership, target membership, venue, field name, previous/new value (only for these low-risk allowlisted fields), decision category, timestamp with timezone and resulting revision in the audit record. Never store credentials or tokens.
- Retention and access to historical values must follow a separately approved Belgian employment/GDPR retention schedule; no indefinite retention is implied by append-only provenance.

## Minimal acceptance tests before implementation
1. Unauthenticated submission and review fail closed.
2. Employee cannot submit for another staff ID or venue.
3. Manager without the dedicated capability, and a manager from another venue, cannot review.
4. Unknown or excluded fields are rejected, including nested/arbitrary patch payloads.
5. Employee can withdraw only their own pending request; terminal requests cannot be changed.
6. Only one concurrent decision succeeds; duplicate idempotency key has no second effect.
7. Approval with stale profile revision changes neither profile nor audit log.
8. Successful approval updates exactly one field, increments revision once and appends one audit event atomically.
9. Rejection does not mutate the profile; employee sees decision category but not private reviewer notes.
10. Self-approval is denied and all projections exclude credentials, pay and health data.

## Dependencies and next implementation step
Before coding, inspect the current profile persistence and revision mechanism and reuse it; do not create a parallel staff profile store. Add a migration only after checking migration history and application state. Then implement the pure validation/authorization command plus focused unit tests, followed by transactional persistence and an authenticated route only after the existing session, CSRF, venue and RBAC gates are verified.

Synthetic identities only. No external communications, deployment, paid services or additional spending. This contract is not legal advice or a determination of Belgian employment-law compliance.
