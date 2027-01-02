# Employee self-service qualification status read

Status: domain-only increment; not an HTTP endpoint and not a station-assignment authorization decision.

## Purpose

Let an authenticated employee inspect the status and validity window of their own recorded qualifications. This complements the existing manager-side station eligibility evaluator without exposing qualification evidence or granting the employee authority to change or verify credentials.

## Projection

The server resolves `venue_id` and `staff_id` from a trusted employee session. The projection returns only record identifier, qualification code/version, status and validity dates. It distinguishes `verified`, `unverified`, `suspended`, `revoked`, `expired`, and `not_yet_valid`. It does not expose evidence files/URIs, reviewer identities, manager notes, other employees, or other venues. It does not claim that a credential is legally sufficient for a particular role; station eligibility remains a separate policy evaluation over the full shift interval.

## Safety and authorization

- No client-selected employee or venue scope is accepted as authority.
- Foreign-employee and foreign-venue rows are excluded before projection.
- Status and validity are read-only; corrections require the existing controlled manager workflow.
- The projection is not an endpoint and must not be exposed until real session middleware, account-to-employee linkage, CSRF/origin protection and route-level RBAC are verified.
- Synthetic fixtures only. No documents, images, biometrics, health data or real staff information.

## Focused test contract

Test own-record projection, foreign employee/venue exclusion, metadata redaction, expiry and not-yet-valid boundaries, explicit unverified/suspended/revoked statuses, trusted identity, timezone-aware timestamps, duplicate identifiers, invalid intervals, bounded limits and source immutability.

## Legal/privacy note

Belgian Data Protection Authority guidance says employees have access rights to information about them in their personnel file, while third-party access must be limited to what is necessary and authorized. Qualification evidence may contain additional personal data and is deliberately excluded from this projection. Retention must be assessed per record category and applicable legal obligation; no universal retention period is hardcoded. This prototype is not legal advice or a compliance certification.
