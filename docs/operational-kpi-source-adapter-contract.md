# Operational KPI source-adapter contract (offline)

Status: design contract only; no live adapter or HTTP route is enabled.

## Scope

Define the Python-side boundary between the existing framework-neutral operational KPI aggregation and future venue systems. This is a read-only adapter contract for the manager dashboard. It does not create transactions, submit orders, contact staff or guests, or claim that unavailable sources contain zero activity.

## Adapter result

Each adapter returns a typed snapshot with:

- `metric_key`: stable allow-listed identifier (for example `accepted_orders`, `open_kitchen_tickets`, `occupied_tables`, `scheduled_shifts`, `clocked_in_staff`, or `captured_revenue_cents`).
- `venue_id`: resolved by trusted server-side context, never accepted from an untrusted request body as authority.
- `value`: non-negative integer in the metric's declared unit; money is integer EUR cents.
- `observed_at`: timezone-aware source observation timestamp.
- `source_as_of`: timezone-aware source watermark, when the upstream system provides one.
- `status`: one of `available`, `stale`, `unavailable`, or `forbidden`.
- `reason_code`: optional bounded machine-readable explanation; never include credentials or personal data.
- `provenance`: stable adapter/source identifier and schema version, not a raw upstream payload.

An unavailable or forbidden result has no numeric value. Do not coerce it to zero. A stale result may retain its last value only when the UI can clearly label it stale and display its observation time. Missing source data must remain distinguishable from a measured zero.

## Required invariants

1. **Tenant isolation:** the caller supplies an already-authorized venue context. Adapters must scope every query to that context and must not accept a client-selected venue as authorization.
2. **Read-only:** adapter interfaces expose reads only. Mutations, payment capture, payroll submission, supplier purchasing, and outbound notifications are out of scope.
3. **Time integrity:** timestamps must include an offset or UTC marker. Reject naive timestamps; do not silently substitute server time for a missing source timestamp.
4. **Metric semantics:** scheduled staff and actually clocked-in staff are separate metrics. A scheduled shift never implies attendance. Order value is not captured revenue; revenue is unavailable unless a verified capture/settlement source exists.
5. **No fabricated history:** time-series buckets are emitted only for source observations that exist. Do not fill missing periods with zero or interpolate operational events.
6. **Least privilege:** callers require manager-level read permission for the resolved venue. Employee-level views must not inherit manager aggregates or expose other employees' records.
7. **Failure containment:** timeout, malformed response, stale watermark, and permission failure map to explicit status/reason codes. Do not leak upstream response bodies, tokens, or connection details.
8. **Auditability:** record adapter identity, schema version, venue scope, query window, result status and observation time in operational logs; avoid logging staff-level payloads.

## Suggested Python protocol

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

MetricStatus = Literal["available", "stale", "unavailable", "forbidden"]

@dataclass(frozen=True)
class MetricSnapshot:
    metric_key: str
    venue_id: str
    value: int | None
    unit: str
    observed_at: datetime | None
    source_as_of: datetime | None
    status: MetricStatus
    reason_code: str | None
    source_id: str
    schema_version: int = 1

class OperationalMetricReader:
    def read(self, *, venue_id: str, window_start: datetime,
             window_end: datetime) -> list[MetricSnapshot]:
        """Read only; venue_id must come from authorized server context."""
        raise NotImplementedError
```

The protocol is illustrative and must be reconciled with the actual checked-in Python domain package before implementation. Validate `window_start < window_end`, timezone awareness, metric allow-lists, units, non-negative counts/cents, and the invariant that `value is None` for `unavailable` and `forbidden`.

## Contract-test checklist for implementation

- Cross-venue identifiers cannot widen a query beyond the authorized venue.
- Scheduled-only shifts do not increment `clocked_in_staff`.
- Missing attendance, settlement, kitchen, table, or reservation sources produce `unavailable`, not zero.
- A genuine zero from a successful source remains `available` with value 0.
- Naive timestamps, reversed windows, negative values and unknown metric keys are rejected.
- Stale data is marked stale and carries its original observation timestamp.
- Timeout and upstream authorization failures do not expose response bodies or secrets.
- Revenue remains unavailable when only order totals or payment intents exist.

## Release gate

This contract is not an authenticated API and is not deployable. Before exposing any route, verify session authentication, CSRF/origin defenses for browser mutations, manager RBAC, server-derived venue isolation, rate limits, secret hygiene, negative tests, and source-specific semantics. Keep all adapters offline/mock until separately authorized and verified. No hosting or paid service is required for this work.
