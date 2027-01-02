# Manager dashboard privacy boundary (2026-12-07)

## Scope

This document governs the offline manager KPI and roster projections already present in `backend/manager_dashboard_*`, `backend/manager_kpi_*`, and `backend/manager_roster_*`. It is an implementation boundary, not a claim that the current prototype is a deployed or GDPR-compliant service.

## Data minimisation rules

| Data class | Dashboard treatment | Export treatment |
|---|---|---|
| Venue identifier | Derived from the authenticated server-side principal; never accepted from a browser filter as authority | Include only the current authorised venue identifier |
| Workforce schedule | Aggregate scheduled headcount and station coverage; do not expose employee-level attendance histories in KPI cards | No names, contact details, contract terms, absence reasons or individual punch timelines |
| Actual presence | Count explicit, valid clock-in events separately from scheduled shifts; schedule alone is not evidence of presence | Aggregate count only |
| Orders, kitchen, tables, reservations and sales | Domain aggregates with source timestamp, freshness and explicit available/unavailable state | Aggregate metrics only; integer cents for money |
| Provenance | Domain, synthetic/offline mode, observation instant and non-live marker | Keep the existing provenance fields; do not export raw source records |

The manager dashboard is not an employee performance or disciplinary scoring system. No individual productivity ranking, inferred health status, automated sanction, wage deduction or attendance penalty may be derived from these aggregates.

## Access and trust boundary

1. Require an authenticated manager/owner principal and derive venue scope on the server.
2. Authorise each source snapshot before composition. Reject a snapshot from another venue, a mismatched instant, or a source marked live when the offline contract requires non-live data.
3. Treat browser-supplied venue IDs, role claims, KPI values, source timestamps and export filters as untrusted.
4. Preserve explicit `unavailable` rather than converting missing data to zero. A displayed zero is valid only when a trusted source explicitly reports zero.
5. Keep roster detail access separate from aggregate KPI access. A manager export must not become a back door to raw staff records.

## Retention and deletion controls

The prototype currently composes in-memory/offline snapshots and has no verified production retention engine. Therefore no automatic deletion or legal retention period is asserted here.

Before persistence is enabled, each venue must configure a documented purpose, category-specific retention period, deletion owner, and any legally reviewed hold/exception process. Keep aggregate analytics separate from identifiable punch, correction and absence records; do not retain raw event detail merely because an aggregate dashboard needs a count. Expiry jobs must be auditable, idempotent and tenant-scoped. A legal hold must be explicit, authorised, narrowly scoped and reviewed; it must not silently become indefinite retention. Deletion must cover derived exports and temporary files as well as primary records, subject to validated legal obligations.

## Export safeguards

- CSV is a derived aggregate report, not a source-of-truth record.
- Export only the fixed metric allowlist; never serialise arbitrary source dictionaries.
- Preserve integer-cent money values and explicit unavailable states.
- Neutralise spreadsheet formula-leading text in every untrusted textual cell before CSV serialisation.
- Do not include employee names, identifiers, absence categories, health data, raw punch events, supplier/customer details or free-text notes.
- Record an export audit event in a future authenticated service: actor, venue, requested period, metric set, creation time and result. Do not invent an audit event when no durable audit store exists.

## Release gates

This prototype remains offline and synthetic. Before any real venue data or public API is enabled, verify authentication, server-derived tenant isolation, route-level RBAC, CSRF/origin protection where cookie sessions are used, secret hygiene, access logging, export authorisation, deletion/retention execution and focused negative tests. Obtain venue-specific GDPR/legal review for purposes, lawful basis, transparency, employee access and retention. This document is not legal advice or a compliance certificate.

## Verification status

Reviewed against the current `develop` tree on 2026-12-07. Existing aggregate CSV and provenance modules were inspected. This document adds policy and release gates only; it does not claim that a retention engine, durable export audit log, public API, or production GDPR controls have been implemented.
