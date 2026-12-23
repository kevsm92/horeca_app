# Staff self-service: privacy-bounded own-record read model v1

Date: 2026-12-23
Branch: develop
Status: implementation contract only; no HTTP route is enabled by this document.
Data: synthetic fixtures only. Incremental spend: €0.

## Scope

Define the minimum read model for a signed-in staff member to inspect their own published shifts and finalized attendance/break history. This is separate from manager roster and privileged HR views. It does not create authentication, attendance capture, payroll, or employee-edit endpoints.

## Authorization contract

1. Resolve the principal from a server-validated session; never accept staff_id, venue_id, role, or employment episode as authority from request parameters.
2. Resolve exactly one active staff employment episode for the principal and requested venue context. If context is absent or ambiguous, deny rather than guessing.
3. Require an active venue membership and capability staff.self.read. The target staff reference must equal the principal's bound staff reference.
4. Apply the same predicate to every query and joined relation, including shifts, station labels, attendance sessions, and break intervals. A parent-row check alone is insufficient if child records can cross venue boundaries.
5. Manager access is a separate capability and route contract; this self-service projection must not become a back door for roster-wide reads.
6. Suspended or offboarded episodes cannot read current self-service data. Historical retention/access after offboarding requires an explicit, separately approved policy and is not inferred here.

## Response projection

Return only:
- opaque shift reference, venue-local date, start/end instants, IANA venue timezone, published status, and station/role display labels needed to understand the shift;
- actual attendance state derived from authoritative kiosk events, with source timestamp and freshness marker;
- finalized work intervals and break intervals, with server-recorded timestamps and explicit correction markers;
- correction-request status and the employee-visible reason/status needed to follow up through a separately authorized workflow.

Do not return other employees' names, schedules, attendance, or contact details; wage rates, earnings, tips, payroll identifiers, bank/tax data, absence diagnosis, manager-only notes, disciplinary records, HR attachments, kiosk credentials, PINs, raw session identifiers, internal authorization claims, or audit secrets.

Unknown, unavailable, stale, not-yet-published, and genuinely empty are distinct states. A scheduled shift is never evidence that the employee clocked in. Missing attendance projection must not be represented as zero hours or absence.

## Time and correction semantics

- Store instants in UTC and render using the venue's IANA timezone; include the timezone identifier in the response.
- Preserve the original kiosk event and identify manager-approved corrections as additional provenance, never destructive edits.
- Label unreviewed correction requests as pending and exclude them from finalized totals. Show original and corrected values once a review is approved.
- Do not calculate statutory overtime, wage entitlement, lateness penalties, or payroll deductions in this read model.
- Cross-midnight shifts belong to the shift's defined local service date while retaining unambiguous UTC instants.

## Minimal acceptance matrix before any route is exposed

| Case | Expected result |
|---|---|
| Active principal reads own published shift | Allowed; allowlisted fields only |
| Principal supplies another staff ID | Ignored or rejected; never changes target |
| Same principal requests another venue | Denied unless separately authorized membership/context exists |
| Another employee's shift or child attendance row is joined | Excluded by query-level scope |
| Suspended/offboarded episode | Denied for current self-service |
| Unpublished shift | Not exposed as a confirmed shift |
| Scheduled but no kiosk event | Scheduled shown; attendance remains unknown/not clocked in |
| Stale attendance projection | Stale explicitly shown, never labeled live |
| Pending correction | Visible as pending; finalized values unchanged |
| HR/pay/health fields exist in storage | Absent from response and logs |
| Missing venue or ambiguous employment episode | Fail closed |
| Session revoked between requests | Denied on the next authorization check |

## Implementation gate

This contract is not permission to expose an endpoint. First verify a real Python persistence layer, authenticated principal/session revocation, CSRF/origin protection for browser mutations, server-derived venue context, capability checks, and negative tests. The inspected develop README explicitly states that the operational KPI slice has no public HTTP endpoint and that authentication, RBAC, venue resolution, and live adapters remain release-gated. No staff data or credentials are to be created until those gates are implemented and verified.

## Dependencies and next slice

1. Implement staff identity and employment-episode persistence with immutable lifecycle audit events.
2. Implement server-side principal-to-staff binding and venue-scoped staff.self.read authorization.
3. Build the read projection over verified published-shift and kiosk-event sources.
4. Add the acceptance matrix as automated tests before a route or React client consumes it.

Belgian working-time and PC/CP 302 rules must be configured and validated separately by qualified review; this projection is not a legal compliance or payroll calculator.
