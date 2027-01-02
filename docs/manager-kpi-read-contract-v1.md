# Manager KPI read contract (v1)

Status: implementation contract only; this does not assert that an HTTP route or live data adapter exists. Python is authoritative for aggregation. React consumes a versioned JSON response. Synthetic fixtures only.

## Trust boundary
- Require an authenticated session and manager/owner read permission.
- Resolve venue identity from the authenticated server-side principal. Never trust a client-supplied venue selector.
- Constrain every source query to that resolved venue; fail closed if venue context is absent.
- Exclude health, payroll, personal contact and privileged HR data.
- This is read-only: no punches, roster writes, payments, notifications or external integrations.

## Response envelope
```json
{
  "schema_version": "1",
  "venue_timezone": "Europe/Brussels",
  "generated_at": "2026-12-22T03:00:00Z",
  "metrics": {
    "staff_clocked_in": {"status": "available", "value": 2, "unit": "people", "source": "attendance_events", "observed_at": "2026-12-22T02:58:00Z"},
    "staff_scheduled_today": {"status": "available", "value": 5, "unit": "shifts", "source": "published_roster", "observed_at": "2026-12-22T02:55:00Z"},
    "accepted_orders": {"status": "unavailable", "reason": "source_not_configured"}
  }
}
```
The example is illustrative, not live data. A measured zero is distinct from an unavailable source. Each metric status is available, empty, unavailable or stale. Authorization failure is request-level HTTP 403. Unavailable metrics have a bounded reason and MUST NOT contain a fabricated numeric value. Stale values, if policy permits returning them, retain their original observation timestamp and remain explicitly stale.

## Initial metric semantics
| Metric | Authoritative evidence | Guard |
| --- | --- | --- |
| Staff clocked in now | Open valid clock-in event without later clock-out | Never infer presence from schedule; deduplicate event IDs. |
| Staff scheduled today | Published shifts intersecting venue-local day | Exclude drafts; count cross-midnight shifts once by stable shift ID. |
| Upcoming shifts | Published shifts starting after snapshot time | No attendance inference. |
| Accepted orders | Persisted accepted order records | Exclude drafts, rejected and cancelled records. |
| Open kitchen tickets | Persisted KDS ticket state | Missing source is unavailable, not zero. |
| Occupied tables | Active seating sessions linked to physical venue tables | Reservation alone is not occupancy; enforce venue scope and uniqueness. |
| Sales / captured revenue | Verified completed sale / payment-settlement records | Never equate order value with captured revenue; refunds and voids need explicit treatment. |

## Time and freshness
- Use RFC 3339 instants with explicit offsets; generated_at is UTC.
- Compute day/week boundaries using the venue IANA timezone, never server-local time.
- Return an observation timestamp per metric; response generation time does not imply source freshness.
- Freshness thresholds are configured per source. Do not invent a universal threshold.
- Source timeout returns unavailable with reason source_timeout, not zero.

## Minimal acceptance tests before route exposure
1. No session -> 401; authenticated non-manager -> 403.
2. Venue A cannot read Venue B, including when a request supplies B as a query parameter.
3. Scheduled-only worker is not clocked in; an open valid attendance event is.
4. Successfully queried empty source differs from missing/unconfigured source.
5. Measured zero remains available with value 0; unavailable carries no numeric value.
6. Cross-midnight shift is counted once; local-day boundary tested across DST.
7. Order value is never labelled captured revenue without verified payment evidence.
8. Timeout and stale source retain explicit status and observation time.
9. Response excludes health, payroll, contact and raw attendance-event details.
10. Schema version and deterministic metric keys are contract-tested.

## Delivery gate
This document alone does not authorize a public endpoint. Implementation must use verified Python authentication/session, CSRF, venue resolution, RBAC and secret controls, with focused tests. Keep offline/local until those controls and source adapters are verified. No paid services, external accounts, real staff/customer data or production deployment.