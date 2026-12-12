# Weekly roster snapshot v0 — 2026-12-01

Scope: manager-facing, venue-scoped weekly roster and explicit punch-evidenced presence for issue #4. This is a contract, **not** a deployed API.

## Read contract

Proposed `GET /api/v1/manager/roster?week_start=YYYY-MM-DD` requires authenticated manager authorization. The server derives `venue_id` from the authenticated session; never accept a client-selected venue. Require a Monday `week_start` in Europe/Brussels. Respond with `venue_id`, `week_start`, `as_of` (offset-aware ISO 8601), and `shifts[]`: stable `shift_id`, `staff_id`, `station_id`, `starts_at`, `ends_at`, `scheduled=true`, `clocked_in`, `presence_source` (`punch` or `none`). Include only shifts whose Brussels-local start date lies in the seven-day window. Sort by start then ID. Never derive actual presence from the scheduled interval.

## Invariants and failure behavior

* All shift and punch instants are timezone-aware; compare instants in UTC, derive the calendar week in Europe/Brussels, and handle DST boundaries by local dates, not fixed 168-hour offsets.
* Filter shifts and punches by authenticated venue. Match punches by venue **and** shift ID. Ignore future punches; latest verified kiosk `in` or `out` event determines observed status. No punch means `clocked_in=false`, `presence_source=none`.
* Reject invalid weeks, malformed intervals, and unknown event kinds. An authenticated but non-manager actor receives 403; unauthenticated receives 401; cross-venue IDs must never leak. Do not expose payroll, absence reasons, or diagnoses.
* This read model does not itself authenticate sessions or establish kiosk trust. Do not expose publicly until those boundaries and tests are verified.

## Focused acceptance checks

1. A scheduled fictional shift without a punch is **not** marked present.
2. A verified in-punch marks present; subsequent out-punch clears presence.
3. Cross-venue shifts and punches cannot influence the response.
4. Non-Monday week and naive timestamps are rejected.
5. Overnight shifts and Brussels DST transitions are grouped by local start date; no automatic employee scoring or disciplinary inference.

## Follow-up

Integrate against the verified Python storage/API, implement manager RBAC and revision-safe weekly publish/edit operations, then derive operational KPIs from verified event sources. All fixtures must remain fictional; no public backend or paid services.
