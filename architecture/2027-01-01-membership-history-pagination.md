# Bounded membership-history reads — 2027-01-01

## Increment

Add a small keyset-paginated read primitive over the append-only
`staff_membership_events` ledger. The existing `MembershipStore.list_events`
returns the full history and can grow without bound. The new page read uses the
per-membership monotonically increasing revision as its cursor and applies the
business, venue, and membership predicates in SQL.

## Contract

- Default page size: 25; maximum: 100.
- `after_revision` is a non-negative integer; the first page uses 0.
- Results are ordered by ascending revision and return at most `limit` events.
- `has_more` and `next_after_revision` allow continuation without offset scans.
- Unknown or out-of-scope membership returns an empty page, not an existence hint.
- No total-count query is performed.
- The function is a persistence primitive, not an authorization boundary. The
  caller must resolve exact venue scope and authorize access before calling it.
- It exposes only existing audit fields; no HR, pay, health, contact or credential
  attributes are introduced.

## Focused tests

The new tests cover page boundaries, continuation without duplicates, venue
scope isolation, unknown membership behavior, and invalid cursor/page sizes.
CI must execute the focused tests before this increment is considered verified.

## Follow-up

An authenticated manager/employee service adapter must enforce different
membership-history visibility rules and issue an opaque signed cursor if the
cursor is ever exposed over HTTP. Do not expose this module directly as an API.
