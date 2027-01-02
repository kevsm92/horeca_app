# Employee shift-receipt history — 2027-01-02

## Bounded increment

Define the employee's read-only history of acknowledgements that they received a particular published shift revision. This complements (and does not replace) the existing `employee_shift_acknowledgement.py` command and the 2027-01-01 published-shift/discrepancy read model. It is not a new login, route, roster mutation, attendance event, or communication integration.

## Read contract

A future pure Python projection may accept only:
- the authenticated principal, with server-resolved active venue and staff identity;
- trusted acknowledgement events from the append-only domain ledger;
- a bounded UTC time window, server-generated timestamp, and limit.

It returns only the caller's own receipts, with opaque acknowledgement/event identifiers, shift identifier, publication revision, acknowledgement instant in UTC, and the explicit meaning `receipt_only_not_shift_acceptance`. Sort newest-first with a stable identifier tie-break. Return an explicit empty list when no receipts exist. Bound the window (maximum 93 days) and page size; do not expose roster notes, colleague identities, pay, HR data, device identifiers, IP addresses, or manager rationale.

## Integrity and privacy invariants

1. Resolve venue and employee exclusively from the authenticated server principal; ignore client-supplied employee or venue IDs.
2. Require active membership and the employee self-read capability. Cross-venue, cross-employee and unauthenticated reads fail closed.
3. Include only committed receipt events for the authenticated employee. A receipt is immutable and bound to the exact `shift_id` and `publication_revision` acknowledged.
4. A later roster publication creates a distinct revision. Never rewrite, migrate or imply acknowledgement of a newer revision.
5. A receipt does not mean acceptance of a contractual change, agreement to work, proof of attendance, proof of clock-in, or waiver of a discrepancy.
6. Scheduled shifts and receipts must never be used to infer actual presence; attendance remains sourced from trusted kiosk events only.
7. Record successful reads through the existing privacy-minimal self-service read-audit boundary, using request idempotency. Do not log returned personal data.
8. Keep this as a domain projection until authenticated HTTP, CSRF/origin protection, venue resolution, RBAC, transactional audit and negative tests are verified. No public endpoint is authorized by this document.

## Focused acceptance tests required before implementation

- Employee A sees only their own receipts; Employee B's receipts remain invisible even when identifiers are guessed.
- An unauthenticated or inactive principal is denied; missing/ambiguous venue context fails closed.
- Receipts from another venue are excluded without leaking their existence.
- Duplicate receipt IDs are rejected; duplicate rows do not inflate counts.
- Each result preserves the exact publication revision and receipt-only semantics.
- Acknowledgement of revision N does not imply acknowledgement of N+1 after republishing.
- Empty history is represented as empty, not as absence or attendance status.
- UTC instants sort deterministically across daylight-saving transitions.
- Window and page-size limits reject invalid, boolean-as-integer, naive-datetime and oversized inputs.
- Response excludes colleague, contact, pay, health, device and manager-only fields.
- Read-audit replay is idempotent and a conflicting request ID fails closed.
- No write to roster, attendance ledger, payroll, or notification adapter occurs.

## Implementation boundary and current status

The existing acknowledgement command and employee shift read projection were inspected on the current `develop` branch. This increment records the missing companion read-history contract only; no executable code or route was added because this run did not provide a checked-out Python test environment or a verified test harness for executing the relevant tests. Treat implementation as pending, not complete. The repository's README also states that the Python operational layer does not expose a public HTTP endpoint; the API/security gates therefore remain in force.

## Next dependency

Implement the pure projection and focused tests in the existing Python domain package, then integrate only behind the established authenticated self-service policy and audit boundary. Verify cross-tenant/employee denial and revision binding before any HTTP exposure.
