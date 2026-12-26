# 2026-12-26 — Kiosk heartbeat persistence slice

**Status:** architecture increment only. This document narrows the prior heartbeat contract to the first persistence boundary. No HTTP route, device polling, live telemetry, employee data, or camera integration is introduced.

## Scope

Persist one latest heartbeat per enrolled kiosk and a bounded append-only sequence ledger so retries and sequence conflicts can be resolved without retaining high-frequency telemetry indefinitely. The manager-facing freshness projection remains a separate read-model concern.

## SQLite schema proposal

```sql
CREATE TABLE kiosk_device_heartbeat (
    device_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    last_sequence INTEGER,
    last_payload_digest TEXT,
    received_at_utc TEXT NOT NULL,
    observed_at_utc TEXT,
    client_version TEXT NOT NULL,
    health_state TEXT NOT NULL CHECK (health_state IN ('healthy','degraded')),
    diagnostic_code TEXT CHECK (
        diagnostic_code IS NULL OR diagnostic_code IN
        ('clock_skew','storage_unavailable','app_update_required')
    ),
    FOREIGN KEY (device_id) REFERENCES kiosk_devices(device_id)
);

CREATE TABLE kiosk_heartbeat_receipts (
    receipt_id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    device_id TEXT NOT NULL,
    sequence INTEGER,
    payload_digest TEXT NOT NULL,
    received_at_utc TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('accepted','duplicate')),
    FOREIGN KEY (device_id) REFERENCES kiosk_devices(device_id)
);

CREATE INDEX kiosk_heartbeat_receipts_device_time
    ON kiosk_heartbeat_receipts(venue_id, device_id, received_at_utc);
```

The registry's immutable enrollment/rotation/revocation audit is not subject to heartbeat retention pruning. The receipt table is operational idempotency evidence, not an attendance record.

## Write transaction

A future `record_kiosk_heartbeat(db, principal, ...)` domain command must:

1. Validate the authenticated principal shape; never accept venue/device identity from request JSON.
2. Validate bounded client version and allowlisted health/diagnostic values. Reject naive or malformed device timestamps; store them only as diagnostic metadata.
3. Start `BEGIN IMMEDIATE` and re-read `kiosk_devices` on the same connection. Require matching device ID, venue ID, enabled state and credential generation. A stale principal fails closed.
4. Canonicalize only the allowlisted payload fields and compute a SHA-256 digest server-side.
5. For a supplied sequence: lower than stored sequence is rejected; equal sequence plus equal digest returns an idempotent duplicate; equal sequence plus different digest conflicts; greater sequence is accepted. A missing sequence is accepted only as a latest-state observation and is not eligible for sequence-based deduplication.
6. Set `received_at_utc` from the server clock in UTC. Never use `observed_at_utc` to decide freshness.
7. Update the latest-state row and append a receipt atomically. Roll back both on any failure.

The function must not open another database connection, perform network I/O under the write lock, or mutate attendance, break, roster, wage, or absence records.

## Freshness read contract

The later manager read model joins the latest state to the authoritative registry. Revocation overrides historical heartbeat state. A configurable policy window yields `online`, `stale`, or `never_seen`; registry/read failures yield `unknown`. `degraded` is an independent health dimension, not a reachability state. Return the server receipt time and policy window used.

Only a same-venue manager/owner with an explicit device-health-read capability may query the projection. No staff, customer or cross-venue endpoint is implied.

## Retention and privacy

Keep the latest-state row while the device is registered. Retain receipt rows only for a documented short operational idempotency window, then prune them in bounded batches. Never prune lifecycle audit rows through this mechanism. Do not store staff identifiers, punch payloads, IP addresses, arbitrary logs, GPS, camera state, credential material or request headers. Before production, set and publish venue-specific retention and access policy.

## Acceptance tests required with implementation

- Schema creation is idempotent and foreign-key enforcement is enabled by the caller's connection setup.
- A valid principal writes only to the registry-derived venue/device row.
- Disabled device, rotated generation and cross-venue principal fail without changing latest state or receipts.
- Server receipt timestamp determines freshness even when device clock is skewed.
- Same sequence/same digest is idempotent; same sequence/different digest conflicts; lower sequence is rejected.
- Revocation wins over a prior heartbeat in the manager projection.
- Health updates never create or modify attendance, break, roster or payroll rows.
- Receipt pruning is bounded and cannot delete registry lifecycle audit.

## Dependency and verification boundary

The current repository has offline SQLite domain modules, not a verified authenticated Python HTTP application. This document does not authorize an endpoint or device deployment. The next code increment is the store + migration + focused unit tests, after inspecting SQLite transaction conventions and confirming the local Python test runner is available. The complete backend suite and security gates remain required before any route exposure.

**Budget/data:** synthetic device metadata only; €0 additional spend; no external service, hardware, real staff data or public deployment.
