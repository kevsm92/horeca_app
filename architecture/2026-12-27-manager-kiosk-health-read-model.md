# 2026-12-27 — Manager kiosk-health read model

## Delivered increment

Add an offline, read-only manager projection over the existing venue kiosk registry and heartbeat store. It classifies each registered device as `healthy`, `degraded`, `stale`, `never_reported`, or `disabled`, with a configurable positive freshness threshold. The threshold is a caller-supplied operational policy, not a legal or food-safety limit.

## Authorization and data boundary

The caller must provide a server-authenticated principal with role `manager` or `owner`, a trusted venue ID, and the explicit `kiosk.health.read` capability. The SQL query filters on that venue in the database. The result contains device ID, coarse health status, last server receipt time, age, bounded client version and enumerated diagnostic code. It deliberately excludes staff identity, attendance, employee location, camera feeds, and behavioural information. It is not an HTTP endpoint and must not be wired to a public route until the existing authentication/session, CSRF/origin, throttling, tenant-resolution and authorization gates are verified.

## Failure and time semantics

`now` must be timezone-aware and is normalized to UTC. The heartbeat store's server receipt timestamp, not the device-observed clock, determines freshness. A missing heartbeat is `never_reported`; a disabled device remains `disabled` regardless of old heartbeat data. Invalid stored timestamps or unknown health states fail closed rather than being presented as healthy. Future receipt times have age clamped to zero for display; the heartbeat writer remains responsible for clock diagnostic classification.

## Verification

Focused synthetic SQLite tests cover venue isolation, status classification, configurable staleness, explicit capability and manager role, trusted venue, naive-time rejection and invalid thresholds. This is a projection only: no heartbeat writes, employee records, attendance changes, network listener, polling, or notifications are added.

## Follow-up

Integrate this projection only behind a verified manager HTTP route. Keep the freshness threshold configurable per deployment/venue and show `never_reported` distinctly from healthy. Do not use device health to infer employee presence or performance.
