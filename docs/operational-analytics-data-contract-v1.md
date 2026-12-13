# Operational analytics data contract (v1)

Status: design contract only; no HTTP route or live source is enabled.
Scope: manager dashboard KPI payloads and privacy-safe aggregation boundaries.
Date: 2026-12-13.

## Trust boundary

The current `horeca_ops.OperationalStats` value object is framework-neutral. It is not an authenticated API. A future adapter MUST resolve the venue from the authenticated server-side principal, authorize a manager/owner role for that venue, and only then call the aggregation layer. Never accept a client-supplied `venue_id` as an authorization scope. Until that adapter and its negative tests exist, keep this data local/offline.

## Metric envelope

Every KPI is represented as:
- `value`: non-negative integer, or `null` when unavailable;
- `status`: `available`, `stale`, or `unavailable`;
- `source`: stable source identifier, not a credential or connection string;
- `as_of`: timezone-aware source timestamp, or `null`.

A zero is a measured zero, not missing data. An unavailable metric MUST have a null value and null source timestamp. A stale metric retains its value and original timestamp and MUST NOT be relabelled fresh by serialization. All timestamps are RFC 3339 with an explicit UTC offset. Money remains integer EUR cents; never serialize a float or infer captured revenue from order value.

## Dashboard payload shape

The proposed versioned representation is:
```json
{
  "schema_version": 1,
  "generated_at": "2026-12-13T08:00:00+01:00",
  "metrics": {
    "actual_clocked_in_staff": {
      "value": 0,
      "status": "available",
      "source": "attendance-events",
      "as_of": "2026-12-13T07:59:00+01:00"
    },
    "captured_sales_cents": {
      "value": null,
      "status": "unavailable",
      "source": "captured-settlement-ledger",
      "as_of": null
    }
  }
}
```

This is illustrative synthetic data, not a live response or a claim that either source is integrated. The complete payload must include only the KPI keys explicitly requested and authorized.

## Privacy and aggregation rules

- Return counts and integer totals, not employee names, individual punch histories, customer identities, order-line details, or free-text notes.
- Attendance means explicit, current clock-in events; scheduled shifts are a separate metric and never imply presence.
- Do not expose health/absence reasons, wage rates, individual productivity rankings, or inferred employee scores in manager operational analytics.
- Apply venue scope before reading source records. Reject cross-venue requests rather than returning an empty-looking success.
- Keep source freshness and unavailable states visible. Do not synthesize demo/live figures when a source is absent.
- Use venue timezone for period boundaries; include the resolved range and timezone in any future time-series response.
- Aggregate sales only from a verified captured-settlement ledger with explicit refund/reversal semantics. Until then, captured sales remains unavailable.

## Required adapter tests before HTTP exposure

1. Unauthenticated request is rejected.
2. Authenticated non-manager cannot read manager KPIs.
3. Venue A principal cannot read venue B metrics, even if a request contains venue B's identifier.
4. Scheduled staff never inflate actual clocked-in staff.
5. Missing source is null/unavailable; measured zero is 0/available.
6. Stale source retains its original `as_of` and stale status.
7. Captured revenue is integer cents and excludes order value, voids, and reversed/refunded amounts according to a verified ledger policy.
8. Serialization preserves timezone offsets and rejects naive timestamps.
9. Response excludes worker/customer identifiers and privileged HR fields.
10. No source adapter means unavailable, not fabricated demo values.

## Implementation boundary and next dependency

The existing pure aggregation module already validates aware timestamps, distinguishes unavailable from zero, tracks staleness, and rejects invalid cents. This milestone adds the missing versioned serialization/privacy contract only. Next implementation dependency: add a pure serializer with contract tests, then integrate it into an authenticated Python HTTP route only after the repository's actual session, role-grant, CSRF/origin and server-derived venue mechanisms are verified. No public endpoint, React integration, external connection, deployment, or spend is authorized by this document.
