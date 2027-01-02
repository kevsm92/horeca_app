# Dashboard sales widgets — contract and release gate

Status: design contract only; no sales feed or public endpoint is asserted to exist.
Scope: issue #5, limited to manager preference semantics and the source-data boundary.

## Per-venue preference

Persist two independent booleans, `recent_sales_enabled` and
`top_sellers_enabled`, keyed by the venue identity resolved by the authenticated
server session. Defaults are disabled. The client must never supply an authoritative
venue key. Only an authenticated venue manager/owner may change these preferences;
read access is limited to authorized manager dashboard roles. A disabled widget
must be omitted from the response and must not trigger its query.

## Response contract (version 1)

The response identifies the schema version, server-resolved venue context (opaque
identifier only where the caller is entitled to see it), generation timestamp,
and each enabled widget's state. Widget state is one of `available`, `empty`,
`unavailable`, or `stale`; unavailable is not zero. Each widget carries its
source watermark and freshness timestamp when available.

Recent sales may return at most three completed sale lines, ordered by trusted
completion time descending with a stable line identifier as tie-breaker. Fields:
stable menu item ID, display name, quantity, completed-at timestamp, and amount in
integer minor units only if the verified source provides it. Refer to a safe menu
image identifier; do not embed image bytes or arbitrary remote URLs.

Top sellers may return at most ten menu item IDs, names, unit counts and rank for
the requested interval. Sort by units descending, then stable menu item ID
ascending for deterministic ties. Category filtering is allowed only if the
authoritative sale-line source has a verified category mapping.

## Source and accounting rules

A sale line is eligible only when its parent sale/order is authoritatively
completed. Exclude cancelled orders and voided lines. Refunds, reversals and
corrections require an explicit documented net-units policy before inclusion;
until then the affected aggregate is unavailable rather than guessed. Never
equate order value with captured revenue. Do not synthesize history from menu
catalogue fixtures or dashboard demo values.

## Cache boundary

Caching is optional and disposable. Any cache key must include server-resolved
venue, widget, period, category and source/version watermark. A cached result is
never authoritative. Invalidate or refresh after completion, refund, void or
correction events. Do not add Redis or external infrastructure; profile before
adding an in-process cache.

## Mandatory verification before enabling

- Manager/owner authorization for preference mutation and venue isolation.
- Disabled widgets are omitted and do not query their source.
- Empty, unavailable and stale remain distinct; no fabricated live values.
- Deterministic ordering and ties; cancelled/voided exclusion; refund policy tests.
- Cache expiry/invalidation if a cache is introduced.
- Analytics payload excludes image bytes and arbitrary URLs.
- Contract tests plus authenticated Python-to-React integration tests.

## Current blocker and safe state

The inspected `backend/` inventory contains manager KPI and sales-series
modules, but this inspection did not establish a canonical completed-sale-line
repository or a tested HTTP route for these widgets. Therefore neither widget
should be enabled or populated from those aggregates yet. The preference contract
can be implemented independently, but the sales payload must remain unavailable
until the source-of-truth and refund/void semantics are verified. No deployment,
external service, real transaction or production data is involved.
