# 2026-12-21 — Recurring availability to roster-preview integration boundary

## Scope

Define the next isolated consumer of the recurring weekly availability preference contract. This is a read-only planning hint for manager roster previews; it is not a roster writer, availability guarantee, absence record, or attendance signal. It is intentionally separate from the recurring-preference creation contract.

## Read model

- Resolve the authenticated manager's venue from the server-side principal.
- Load only active preferences for staff memberships in that venue and only within the requested roster week.
- Resolve each weekday's local wall-clock interval using the preference's validated IANA timezone. Do not compare naive wall-clock values to UTC instants or infer a venue timezone for an employee.
- Expand a local interval to instants only after an explicit DST policy is selected. A nonexistent local time (spring gap) is flagged for human review; an ambiguous local time (autumn fold) must not be silently assigned fold 0.
- Preserve the source preference ID, revision and effective-date range in each preview annotation so managers can inspect provenance.
- Return a neutral state: `preference_conflict`, `preference_clear`, or `preference_unresolved`. `preference_clear` means only that no recorded preference conflicts; it does not mean the employee is available.

## Manager workflow

The preview may annotate a proposed shift and request an explicit human acknowledgement of an unresolved or conflicting preference. It must not block publication automatically, edit the preference, send a notification, infer consent, penalize the employee, or modify the roster. A manager override must capture actor, timestamp, reason category and the exact preference revision reviewed. Keep free-text reasons out of the default event to minimize personal data.

## Required focused tests before implementation

1. A preference from another venue is never returned, even with a guessed ID.
2. Inactive and out-of-effective-range revisions do not annotate the preview.
3. Monday-to-Sunday expansion uses the preference's own IANA zone, not server timezone or venue timezone.
4. DST gap and fold occurrences remain unresolved until an explicit policy exists; no implicit instant is generated.
5. A conflict annotation never changes shift times or publication state.
6. A clear annotation is not serialized as an availability guarantee.
7. Preview provenance identifies the exact preference revision.
8. Manager override audit is append-only and cannot rewrite the source record.

## Security and privacy gates

This read model requires authenticated manager authorization and server-derived venue scope. Employee self-service remains limited to the employee's own preference. Do not expose reasons, diagnoses, health data or unrelated HR fields. Use synthetic identities only. Do not introduce mobile punches, notifications, payroll effects, or external integrations.

## Verification status

Architecture-only increment. No implementation or tests are claimed in this commit. The preceding recurring-preference domain contract and its focused eight-test suite remain the implementation prerequisite; this document defines the next consumer boundary, not evidence that the consumer exists.
