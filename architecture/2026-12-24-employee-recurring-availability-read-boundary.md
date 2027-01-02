# Employee recurring-availability self-service read boundary — 2026-12-24

Status: design increment; no HTTP route or new persistence added in this change.
Scope: expose an employee's own recurring weekly availability preferences through a future authenticated self-service projection. This is distinct from the existing create/revise/revoke validators and SQLite store.

## Contract

The projection accepts only a trusted authenticated principal plus the venue and staff identity already resolved by the server. It must reject unauthenticated callers, a venue mismatch, or a staff identity mismatch. It must not accept client-supplied venue/staff IDs as authority.

Input rows are fetched from trusted storage using both `venue_id` and `employee_id` predicates. The projection returns only:
- preference ID and revision;
- weekday (ISO weekday convention documented at the API boundary);
- local start/end wall-clock values and IANA timezone;
- effective start/end dates;
- employee-provided label and active/revoked status.

It must not return another employee's rows, manager notes, actor identifiers, internal audit metadata, invitation/session information, or other HR fields. Audit history remains a separate, purpose-limited view.

## Semantics

- A recurring preference is advisory input to roster planning, not a contractual guarantee, approved leave, shift assignment, or attendance event.
- A preference must never be rendered as an employee being available or present now.
- Local wall-clock intervals retain their named IANA timezone. DST ambiguity/gap handling remains the responsibility of the existing fail-closed preview resolver; this read projection does not invent UTC instants.
- Revoked preferences may be returned as historical self-service records, but must be clearly marked and excluded from active planning.
- Empty results are a valid empty state, not an error.
- The endpoint must be authenticated and rate-limited before exposure; no public or unauthenticated route is authorized by this document.

## Focused acceptance tests required before implementation is exposed

1. Unauthenticated principal is rejected.
2. Principal venue mismatch and employee mismatch are rejected.
3. Storage query is constrained by both trusted venue and employee identifiers.
4. Foreign-venue and foreign-employee rows never appear in output, even if IDs collide.
5. Output is allow-listed; audit actor IDs and unrelated HR fields cannot leak.
6. Active and revoked states remain distinguishable; revoked entries are not active planning inputs.
7. Empty result returns an empty collection.
8. Local time and IANA timezone are preserved without implicit UTC conversion.
9. Projection does not infer a shift, attendance, approval, or legal availability status.

## Dependencies and next step

Implement a pure projection function and focused unit tests, then add a manager/self-service authorized route only after the current Python test-collection failure is diagnosed and the authentication/session/CSRF gates are verified. Keep this read boundary domain-only until those gates pass. Synthetic staff records only; no external notifications, payroll actions, mobile punches, or production data.
