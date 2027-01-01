# HORECA Time — break interval invariants v1

Date: 2027-01-01
Branch: develop
Status: implementation-ready domain specification; no runtime endpoint or attendance capture is enabled.
Scope: one bounded workforce increment — trustworthy start/end break interval semantics for the approved venue-bound kiosk.

## Boundary

HORECA Time remains a separate Python modular monolith and SQLite database. Only a provisioned, venue-bound shared kiosk may create clock or break events. No employee mobile punch, passive monitoring, biometric recognition, external notification, payroll submission or real staff data is introduced. Main HORECA may consume a freshness-marked projection, but must not write directly to the Time database.

## Event and interval model

Append-only event kinds are `BREAK_STARTED` and `BREAK_ENDED`, each carrying an opaque event ID, venue and kiosk IDs, employment-episode reference, server-generated UTC instant, idempotency key, sequence/version, and audit correlation ID. Store the venue's IANA timezone as contextual metadata for display; UTC remains the canonical instant.

A materialized `break_interval` is a projection of those events, not an independently editable source of truth. It contains start_event_id, optional end_event_id, derived duration, state (OPEN, CLOSED, or REVIEW_REQUIRED), and projection version. Preserve the original events if a correction is approved; corrections append adjustment/review events and never rewrite the source timestamps.

## Transition invariants

1. A break can start only for an active, venue-authorized staff employment episode with exactly one open WORKING attendance session and no open break.
2. A break can end only when exactly one matching break is OPEN for that same attendance session and venue.
3. Starting a second break, ending a nonexistent break, ending another worker's break, or using a kiosk from another venue fails closed without mutation.
4. A successful start/end event and its audit/outbox records commit atomically. A replayed idempotency key returns the original outcome and creates no second event.
5. Concurrent start/end requests serialize through a transaction and optimistic session version. At most one transition succeeds; stale requests receive a conflict and cannot leave an orphan interval.
6. Clock-out while a break remains OPEN is rejected pending an explicit, authorized resolution. The system must not silently synthesize a break end or infer the end time.
7. A kiosk outage or uncertain device/server clock must not create an authoritative offline timestamp. Fail closed and show a clear unavailable state.
8. An open break crossing local midnight remains one interval with exact UTC instants; do not split it at midnight. DST changes affect local rendering only, not elapsed duration.
9. Impossible ordering (end <= start), mismatched session/venue/employee references, duplicate event IDs, or a broken event sequence moves the projection to REVIEW_REQUIRED and raises an auditable manager exception; it is never converted to a valid closed interval automatically.
10. A manager-approved correction records the requested replacement/interpretation, reason code, evidence reference where appropriate, reviewer, server time and prior/current revision. It does not erase the original event or backdate an unreviewed punch.

## Privacy and presentation

- Employee self-service may see only their own break intervals and the minimal correction status permitted by policy.
- Managers see venue-scoped operational exceptions and only the detail needed to review them; HR-sensitive notes remain separately permissioned.
- Never expose kiosk PINs, raw device credentials, unrelated staff records or diagnosis/health information in payloads or logs.
- Distinguish OPEN break, CLOSED interval, unavailable projection and REVIEW_REQUIRED. Do not equate a scheduled break with an actual break or present missing data as zero.
- Keep retention and access windows configurable only after Belgian legal, collective-agreement and GDPR review. No automatic penalty, wage deduction or disciplinary inference follows from a missing/long/short break.

## Focused acceptance test vectors

1. Valid start then end produces one closed interval whose duration equals the difference between server UTC instants.
2. Duplicate start and end requests with the same idempotency key produce exactly one event each.
3. Second start, end without start, and clock-out with an open break are rejected without state mutation.
4. Two concurrent starts for one attendance session yield one success and one conflict; only one open interval exists.
5. Cross-venue kiosk, inactive employment episode and unauthorized staff reference are denied without leaking record existence.
6. Break end for another employee/session is denied.
7. Cross-midnight and DST overlap fixtures preserve exact UTC duration and venue-local rendering with offset.
8. Clock rollback, end-before-start, event sequence gap and projection corruption become REVIEW_REQUIRED; no automatic pass or synthetic end is generated.
9. Approved correction appends provenance and preserves the original start/end events; unauthorized reviewer and replayed correction are rejected.
10. Employee read returns only own intervals; manager read is venue-scoped; logs exclude secrets and unnecessary personal data.
11. Kiosk offline state creates no authoritative event and no local timestamp is silently promoted after reconnect.
12. No mobile punch route, public endpoint, external message, payroll action, payment or paid dependency is introduced.

## Legal configuration guardrail

This module records factual events; it does not decide whether a particular break duration, timing, paid status or exception is lawful. Belgian rules depend on the applicable law, joint committee (including whether CP/PC 302 applies), collective agreements, work regulations, contract and any valid derogation. The FPS Employment describes general working-time and rest principles and sectoral exceptions; venue-specific validation is required before automated compliance warnings or wage calculations are enabled:
- https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and
- https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden

The 2027-01-01 PC 302 index sheet reports a 4.167% indexation for hourly minimum and effective wages, but that is not a break rule and must not be used to infer an individual's wage:
- https://www.hetacv.be/docs/default-source/acv-csc-docsitemap/6000-centrales/6330-acv-voeding-en-diensten---sporta-csc-alimentation-et-services---sporta/6430-sectoren-%28overzicht-met-links%29-secteurs-%28aper%C3%A7u-avec-liens%29/horeca---pc-302/lonen-2026.pdf

## Implementation dependency

Before code or routes are enabled, inspect and verify the actual Python/SQLite Time source and test harness, then implement the transaction/unique constraints and focused tests above. The currently inspected README and architecture files establish the intended boundary but do not expose a verified HTTP/auth implementation or runnable backend test harness. Keep this document design-only until those artifacts and security gates are available.
