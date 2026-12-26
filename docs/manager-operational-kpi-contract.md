# Manager operational KPI contract — bounded foundation

Date: 2026-12-13 (Europe/Brussels)
Scope: one backend contract/design increment for issue #4. This document does not claim that KPI endpoints or source aggregates exist.

## Availability semantics

Every KPI value must carry an explicit state:
- `available`: value computed from a verified source and bounded query window.
- `empty`: source is available and the query completed, with no qualifying records.
- `unavailable`: no trustworthy source or required integration exists.
- `forbidden`: caller lacks the required venue-scoped permission.
- `stale`: a previously computed value is beyond its declared freshness bound.
- `error`: query failed; never substitute zero.

A zero is a valid numeric value only when state is `available` and the aggregation actually returned zero.

## Response envelope (v1 proposal)

```json
{
  "schema_version": "1",
  "metric": "completed_orders",
  "state": "unavailable",
  "value": null,
  "unit": "count",
  "currency": null,
  "period": {
    "start": "2026-12-07T00:00:00+01:00",
    "end": "2026-12-14T00:00:00+01:00",
    "timezone": "Europe/Brussels"
  },
  "source": null,
  "computed_at": null,
  "fresh_until": null,
  "reason_code": "SOURCE_NOT_VERIFIED"
}
```

Illustrative only, not live data. Server derives venue identity from the authenticated session; the request must not select or override venue scope. Timestamps are offset-aware and period boundaries are half-open [start,end).

## Metric source gates

| Metric | Required authoritative source | Until verified |
|---|---|---|
| Clocked-in staff | Accepted kiosk punch events joined to active staff/venue assignments | unavailable |
| Scheduled staff | Published roster revision | unavailable |
| Accepted orders | Persisted order state with explicit acceptance timestamp | unavailable |
| Open kitchen tickets | KDS ticket state and event timestamps | unavailable |
| Occupied tables | Active seating-session assignment | unavailable |
| Reservations | Venue-scoped reservation records and status history | unavailable |
| Sales/revenue | Completed sale ledger; refunds/voids/reversals defined | unavailable |

Scheduled shifts must never imply actual presence. Order value is not captured revenue. Sales aggregates must exclude cancelled/voided lines and account for refunds/reversals explicitly.

## Authorization and query rules

- Require authenticated session and manager/owner permission for the server-resolved venue.
- Query predicates include the server-resolved venue ID; reject client-supplied venue selectors.
- Use bounded period windows and allowlisted metric identifiers; parameterize SQL.
- Return only aggregate values and provenance fields, not employee-level punch detail.
- Apply consistent venue timezone rules; preserve UTC instants with offsets for presentation.
- Fail closed on missing session, permission, venue membership, or source schema.

## Implementation dependencies / status

Repository inspection on 2026-12-13:
- `main` README confirms repository initialization and branch workflow.
- Reading `README.md` from `develop` returned HTTP 404; the branch exists but this path was not available there.
- GitHub repository commit search returned only the 2026-11-10 initialization commit. File search did not surface roster/dashboard implementation.
- Issue #4 describes a roster increment (`05db6f6`) but that abbreviated SHA and its source files were not independently recoverable through available repository reads in this run.

This is a contract foundation only. No API, database migration, React integration, or automated test execution is claimed. Before implementing endpoints, recover/verify the actual Python app, authentication/session model, venue RBAC, roster source, and current frontend integration commit. Do not expose a public endpoint until session/CSRF/authorization/tenant-isolation/secret-hygiene gates pass.

## Safety and cost

Synthetic data only. No real staff/customer data, payroll, mobile punches, external notifications, payment activation, deployment, paid dependencies, or spending. This document is not a compliance certification.
