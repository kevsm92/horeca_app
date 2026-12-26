# Operational KPI source contract (internal)

Status: design contract for the manager dashboard; not an HTTP API or a claim of live data.
Scope: define truthful per-KPI provenance so the dashboard cannot accidentally label mixed-age or missing sources as current.

## Response semantics

Each KPI is represented independently:
- `value`: non-negative integer, or `null` when unavailable. Money values are integer EUR cents.
- `status`: `available`, `stale`, `unavailable`, or `forbidden`.
- `source`: stable internal source identifier, or null when no source is configured.
- `as_of`: timezone-aware source observation timestamp, or null when unavailable.
- `unit`: explicit unit (for example `people`, `orders`, `tickets`, `tables`, `EUR_cent`).

Do not collapse states:
- `available` with value 0 is a verified zero.
- `unavailable` with null means no trustworthy source/value exists.
- `stale` retains its last known value and original `as_of`; it is not current.
- `forbidden` has no value and must not reveal whether protected records exist.

## KPI-specific provenance

A dashboard response must carry an independent `as_of` for every KPI. Do not apply a single global timestamp to unrelated sources (attendance, roster, orders, kitchen, tables, reservations and captured sales). The response generation timestamp is metadata only; it is not evidence that each source was refreshed then.

The manager view must distinguish:
- actually clocked-in staff from scheduled staff; schedule membership never implies attendance;
- upcoming shifts from currently staffed stations;
- accepted orders from completed/captured sales;
- order value from captured revenue, refunds and voids;
- occupied tables from reserved or unavailable tables.

Never derive sales from order totals without a verified completed-sale ledger. Never turn absent adapters into zero-valued metrics.

## Time and freshness

All timestamps must be timezone-aware instants. Serialize as RFC 3339 with offset (prefer UTC `Z` on the wire); render in the venue's configured IANA timezone. Each source adapter owns its freshness threshold. If the threshold is exceeded, return `stale` while preserving the original observation time. Future source timestamps are invalid. Do not invent a default threshold until the source's update cadence is established.

## Authorization and tenant boundary

This contract is internal until implemented behind the authenticated Python application. Venue identity must be resolved from the authenticated server-side principal, never accepted from a query parameter or request body as authority. Manager/owner role authorization is required. A caller lacking permission receives a non-enumerating forbidden response. No public endpoint, client-selected venue, staff-level individual analytics, or production data is authorized by this document.

## Implementation and verification gates

1. Add per-source timestamps and freshness policy to the Python aggregation model.
2. Add tests for mixed source ages, unavailable versus zero, forbidden non-disclosure, invalid/future timestamps and venue isolation.
3. Connect only verified repositories/ledgers; do not fabricate historical time series.
4. Add authenticated route and React contract integration only after session, CSRF, RBAC and tenant isolation are verified.
5. Keep fixtures fictional. No external polling, notifications, payment activation, deployment or additional spend.

This is an internal engineering contract, not legal certification, an operational compliance attestation, or a live-data guarantee.