# Staff attendance event contract (design slice)

Status: implementation contract only; no attendance endpoint is exposed by this document.
Scope: distinguish scheduled work from recorded attendance for the synthetic, venue-scoped workforce model.

## Canonical records

A scheduled shift is a planning record, not evidence that a person attended. It has a stable shift ID, server-resolved venue ID, staff ID, station/role assignment, local venue date, IANA timezone, and start/end instants. Persist instants in UTC and retain the IANA timezone used to interpret the roster. A shift may cross midnight; its end instant must be later than its start instant even when the local end clock time is earlier.

An attendance punch is a separate factual event: immutable event ID, venue ID, staff ID, event type (`clock_in` or `clock_out`), UTC occurrence instant, venue timezone, source (`approved_kiosk` only), and idempotency key. Do not accept client-supplied venue identity as authority. Mobile punches are out of scope.

## Derived status (never inferred from schedule)

- `scheduled`: a published shift exists; no valid clock-in event is recorded.
- `present`: a valid clock-in exists and no later valid clock-out closes that attendance interval.
- `completed`: a valid clock-in is followed by a valid clock-out.
- `unknown`: attendance source is unavailable, incomplete, or contradictory.
- `not_scheduled`: no shift applies to the queried instant.

A scheduled person is never counted as present solely because the current time falls inside a shift. Missing attendance data is `unknown`, not zero attendance and not absence.

## Write invariants

1. A punch is append-only. Corrections are separate manager-authorized records referencing the original event, reason, actor, timestamp, and expected revision; never rewrite or backdate the original.
2. Enforce venue/staff authorization on the server and derive venue scope from the authenticated principal.
3. Enforce idempotency within the venue and actor/source scope. Replaying a key with identical content returns the original result; reusing it with different content is a conflict.
4. Reject duplicate open intervals for the same staff member and venue. Reject clock-out without an open interval. Serialize concurrent punch writes and re-check the invariant inside the transaction.
5. A manager correction must preserve the original event and expose both original and corrected interpretations in audit history. No automatic penalty, wage deduction, or disciplinary outcome follows from a punch anomaly.
6. Only the approved kiosk adapter may originate punches. Do not add GPS, continuous tracking, camera-based attendance, or mobile punch capability.

## Minimum focused test matrix

| Scenario | Expected result |
|---|---|
| Published shift, no punch | `scheduled`, never `present` |
| Clock-in during shift | `present` |
| Clock-in then clock-out | `completed` |
| Missing/unavailable punch source | `unknown` |
| Cross-midnight shift | Correct UTC interval and venue-local display date |
| Duplicate identical idempotency key | Same event/result, one stored event |
| Same key with changed payload | Conflict; no second event |
| Concurrent second clock-in | One accepted; competing write rejected |
| Clock-out without open interval | Rejected; audit reason |
| Cross-venue read or write | Denied; no data disclosure |
| Staff reads another staff member's punches | Denied unless explicitly authorized manager role |
| Correction request | Separate audited correction; original immutable |
| Mobile-originated punch | Rejected |

## Integration boundary and release gates

This contract is not an API implementation and must not be presented as live attendance. Before exposure, implement it in the existing Python persistence layer, add transactional/concurrency tests, authenticate every route, derive tenant scope server-side, enforce manager/staff RBAC, and verify CSRF/session protections for browser writes. Use synthetic workers only. Do not deploy a public backend or connect payroll.

## Next dependency

Inspect the current `develop` Python attendance and shift schema, then map this contract onto the existing tables and transaction boundaries. Implement only after confirming existing models and test conventions; preserve existing records and avoid parallel duplicate schemas.
