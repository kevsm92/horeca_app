# 2026-12-26 — Kiosk device health heartbeat contract

**Scope:** one offline-first operational-health slice for the already specified venue kiosk registry. This does not add an HTTP endpoint, network polling, a live device, employee tracking, or any change to attendance events.

## Why this increment is separate

The existing registry models enrollment, credential rotation and revocation; the attendance event store separately models immutable clock/break events. Neither lifecycle state nor a successful historical punch tells a manager whether a kiosk is currently reachable. A narrowly scoped health signal helps distinguish a device outage from an absence of attendance events without treating connectivity as proof that an employee is present.

## Contract

A heartbeat observation is accepted only from a device already authenticated by the trusted kiosk registry. The server resolves `venue_id` and `device_id` from that authenticated principal; request-supplied tenant or device identifiers are ignored/rejected. The record contains:

- server-derived `venue_id` and `device_id`;
- server-received `received_at_utc` (authoritative for freshness);
- optional device-reported `observed_at_utc`, treated as diagnostic and never authoritative;
- a monotonically increasing device-local `sequence` where available;
- a bounded `client_version` string and coarse `health_state` allowlist (`healthy`, `degraded`);
- optional allowlisted diagnostic codes (for example `clock_skew`, `storage_unavailable`, `app_update_required`), never arbitrary logs or personal data.

Do not collect GPS, camera/microphone state, browsing/activity telemetry, worker identifiers, punch payloads, or free-form diagnostic text. Heartbeats are device-level operational metadata, not employee monitoring.

## Freshness projection

The manager read model returns one of:

- `online`: latest authenticated server receipt is within the configured freshness window;
- `stale`: a prior heartbeat exists but is older than that window;
- `never_seen`: no heartbeat has been received;
- `revoked`: the trusted registry says the device is revoked;
- `unknown`: health cannot be determined (for example, registry/read failure).

The freshness window is venue-configurable with a conservative default chosen at deployment; it is not a legal or attendance threshold. Every response includes the server receipt timestamp and the policy window used. Do not convert `stale`, `never_seen`, or `unknown` into `offline` certainty. A device reporting `degraded` remains distinct from reachability.

## Ordering, replay and clock integrity

1. Authenticate device credential and re-check active registry state before accepting a heartbeat.
2. Use server receipt time for all freshness decisions; reject malformed or naive timestamps.
3. If a sequence is supplied, reject regressions and treat exact retries idempotently. A repeated sequence with different content is a conflict.
4. Device clock skew is a diagnostic only; it must not rewrite punch timestamps or infer when a worker arrived/departed.
5. Registry revocation takes precedence over any earlier heartbeat. A heartbeat racing revocation must serialize with the same trusted device-state transaction boundary used by attendance writes.
6. Retain only the latest health projection plus a bounded operational audit history. Define retention and access purpose before production; do not retain high-frequency telemetry indefinitely.

## Authorization and privacy

- Device writes require an active authenticated kiosk principal; the venue comes only from registry storage.
- Health reads require a manager/owner operational-device-read capability scoped to the principal's venue.
- Staff members, other venues and customer-facing routes receive no device inventory or diagnostics.
- The manager view must not reveal credential material, hashes, raw request headers or internal exception text.
- No worker identity or attendance conclusion may be derived from a heartbeat. Scheduled shifts remain scheduled; only validated attendance events establish recorded presence.
- A kiosk outage may trigger an operational maintenance task, but never a staff absence, lateness flag, wage change or disciplinary action.

## Minimum implementation tests

- unauthenticated, unknown, pending and revoked devices cannot write heartbeats;
- request-supplied venue/device values cannot redirect a write across tenants;
- venue A manager cannot read venue B device health;
- server receipt time, not device clock, determines freshness;
- stale, never-seen, revoked, degraded and unknown remain distinct;
- duplicate sequence + identical payload is idempotent; lower sequence and same sequence/different payload fail closed;
- revocation racing heartbeat cannot leave a revoked device projected as online;
- health events contain no staff identifiers, credential values, arbitrary logs or location data;
- a heartbeat never creates or mutates a clock-in, clock-out, break or roster record;
- retention pruning cannot delete the registry's immutable enrollment/rotation/revocation audit.

## Dependencies and status

Implementation depends on the existing authenticated Python service boundary, capability-based manager authorization, transactional SQLite conventions, registry revalidation and a reviewed retention policy. The current repository components are offline domain/store modules, not a public HTTP service. This contract intentionally does not expose a route or start polling.

**Verification:** contract-only increment. No executable code or tests were changed or run in this milestone. Before implementation, inspect the current registry transaction semantics and test discovery/import conventions, then add a small SQLite health store and focused tests. Synthetic device metadata only; €0 spend; no real staff data, public endpoint, external service, or deployment.
