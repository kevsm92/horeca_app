# Manager operational KPI provenance contract — v1 (2026-11-30)

Status: **architecture contract only; NOT an implemented API or verified live feed**. Scope: issue #4, one narrow milestone: prevent the manager dashboard from representing inferred, synthetic, or missing operational statistics as live observations.

## Proposed Python endpoint

`GET /api/v1/manager/operational-snapshot?as_of=2026-11-30T22:00:00Z`

Authenticate using the existing server-side session mechanism when verified; derive venue ID exclusively from the authenticated principal's permitted venue membership. Require manager/owner permission; return 401 for unauthenticated, 403 for insufficient role, and never accept a client-selected tenant as an authority. Set `Cache-Control: no-store`. No public exposure before security tests pass.

Response envelope (illustrative, **fictional values**):

```json
{
  "schema_version": 1,
  "venue_timezone": "Europe/Brussels",
  "generated_at": "2026-11-30T22:00:00Z",
  "mode": "synthetic",
  "metrics": {
    "clocked_in_staff": {"status": "unavailable", "value": null, "unit": "people", "source": null, "observed_through": null},
    "scheduled_staff": {"status": "unavailable", "value": null, "unit": "people", "source": null, "observed_through": null},
    "accepted_orders": {"status": "unavailable", "value": null, "unit": "orders", "source": null, "observed_through": null},
    "open_kitchen_tickets": {"status": "unavailable", "value": null, "unit": "tickets", "source": null, "observed_through": null},
    "occupied_tables": {"status": "unavailable", "value": null, "unit": "tables", "source": null, "observed_through": null},
    "captured_sales_cents": {"status": "unavailable", "value": null, "unit": "EUR_cents", "source": null, "observed_through": null}
  }
}
```

## Invariants

- Metric `status` is exactly one of `available`, `unavailable`, `stale`. Only `available` may have a nonnegative integer `value`, nonempty verified `source`, and UTC `observed_through`; unavailable must have null value/source/timestamp. Stale data must never be rendered as current and must retain source/time if known.
- `mode` is `synthetic` or `verified`; synthetic snapshots must be visibly labelled **Demo** even when metrics are available. No metric may be labelled Live merely because a request succeeded.
- `clocked_in_staff` comes only from authorized kiosk punch-in events not matched by punch-out as of the query cutoff; scheduled roster entries are **not** proof of presence.
- `scheduled_staff` comes from published roster shifts overlapping the cutoff; unpublished drafts and unknown shifts do not count.
- `accepted_orders` counts only accepted order records; cart intents and unsubmitted QR orders do not count.
- `open_kitchen_tickets` counts authoritative nonterminal KDS tickets; missing reconciliation source yields unavailable, not zero.
- `occupied_tables` counts active seating sessions for physical tables, with venue-scoped uniqueness; reservations alone are not occupancy.
- `captured_sales_cents` requires authoritative verified capture/settlement evidence. Order totals, pending payments and mock charges **must not** be represented as captured revenue. With mock-only payments, this metric is unavailable.
- Use timezone-aware UTC instants for event cutoffs and freshness. Week and day windows are calculated in the venue's IANA timezone; do not aggregate naive local timestamps around DST.
- Never include employee names, punches, pay, absence, health or individual productivity scores in this aggregate. Avoid storing dashboard request parameters that reveal employee records.

## Minimal acceptance tests required before implementation is called complete

1. No session -> 401; staff-only session -> 403; manager venue A cannot read venue B.
2. Missing underlying domain source -> `unavailable` + null, never `0`; legitimate empty verified dataset -> `available` + `0`.
3. Scheduled-only worker does not increase `clocked_in_staff`; kiosk clock-in followed by clock-out changes the count correctly.
4. Synthetic accepted order with no captured payment does not increase `captured_sales_cents`.
5. UTC cutoff and Europe/Brussels DST boundaries do not double count shifts/events.
6. Response never exposes guest/staff identifiers; API failure and stale source cannot silently fall back to fabricated live numbers.

## Implementation dependency

First inspect the actual Python HTTP application, session/RBAC and venue-scoped order, roster, kiosk, KDS, table and payment storage on `develop`. Implement **one** metric backed by a verified source and its focused tests per future increment. Frontend consumes only implemented versioned contracts, showing unavailable/stale states. No deployment, external integration, real employee data or payment activation is authorized by this document.
