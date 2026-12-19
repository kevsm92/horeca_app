# Manager workforce analytics: repeated-query disclosure controls

Date: 2026-12-07  
Status: design increment; offline prototype only

## Problem

The existing small-cohort helper suppresses individual trend buckets below a minimum cohort. That alone does not prevent reconstruction by repeated queries: a manager may compare overlapping date ranges, adjacent bucket groupings, or filtered versions of the same workforce metric and subtract published totals. This is a disclosure risk even when every individual response meets the minimum threshold.

## Required query policy before authenticated analytics endpoints

1. **Canonical dimensions:** expose only a fixed server-owned allowlist of workforce aggregate dimensions and bucket granularities. Reject arbitrary employee, role, station, shift, date, and filter combinations unless each has a documented operational purpose and privacy review.
2. **Stable cohort rule:** apply the same venue-scoped minimum cohort threshold to every equivalent workforce trend view. Never lower it based on a client parameter. A venue may raise the threshold after review; it may not lower the platform floor.
3. **Complementary suppression:** where a total and its components would reveal a suppressed cell by subtraction, suppress at least one additional component or the total. Return an explicit `suppressed_complementary` state, not zero.
4. **Overlap controls:** prevent arbitrary overlapping range queries from exposing a protected cell through differencing. Prefer a small set of canonical, non-overlapping reporting periods. If custom ranges are later approved, maintain a server-side query ledger and apply a privacy-reviewed query budget / overlap rule before returning data.
5. **No client-controlled identity:** derive principal, venue and permissions from the authenticated server context. Never accept a venue identifier, cohort threshold, role claim or suppression override as authority from the browser.
6. **No individual drill-through:** aggregate trend endpoints must not link to names, employee identifiers, punch timelines, absence reasons, health data or contract details. Roster access remains a separately authorised operational workflow.
7. **Safe exports:** apply the same canonical period and suppression rules before CSV/PDF generation; preserve suppression states and explain them in the export. Do not offer a more detailed export than the on-screen authorised view.

## Response semantics

- `available`: value is available under the approved aggregation policy.
- `unavailable`: source data is absent or not trustworthy; value is null.
- `suppressed_small_cohort`: cohort is below the configured floor; value is null.
- `suppressed_complementary`: value is withheld to prevent reconstruction from totals/components; value is null.

Suppressed and unavailable values must never be serialized as numeric zero. A displayed zero is permitted only for an available, trusted aggregate whose actual value is zero.

## Audit and privacy review

For a future authenticated service, record only the minimum metadata needed to detect repeated-query abuse: actor, venue, canonical metric identifier, canonical period identifier, policy version, timestamp and decision. Do not store raw employee-level query results in the ledger. Define access, retention, review and deletion for this ledger before enabling persistence. Query budgets are a privacy control, not a substitute for access control or a GDPR lawful-basis assessment.

## Acceptance checks for implementation

- A small cell is suppressed consistently across equivalent dashboard and export paths.
- A visible total cannot reconstruct a suppressed component by subtraction.
- Overlapping custom periods cannot be used to recover suppressed values.
- Client attempts to lower the threshold or change venue are rejected.
- Unavailable, small-cohort and complementary-suppression states remain distinguishable.
- No employee-level fields appear in analytics payloads or exports.
- Operational live headcounts remain available to authorised managers; this trend-privacy policy must not impair safe shift operation.

## Limits

This design does not claim anonymisation, differential privacy, GDPR compliance or protection against every inference attack. It does not change payroll, attendance, roster publication or disciplinary decisions. Implementation requires a query-ledger persistence design, authenticated route integration, tenant/RBAC tests and a venue-specific privacy review. The current repository prototype remains offline and synthetic.
