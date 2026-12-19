# 2026-12-08 — Outbox to offline adapter bridge v1

Status: implemented mapper and focused unit tests; no worker, network transport or live integration
Branch: develop
Budget/data boundary: €0; synthetic identifiers only

## Increment

`backend/outbox_adapter_bridge.py` maps one allowlisted `operational.check_due.v1`
outbox row to the existing `OfflineFakeAdapter`. The immutable event ID is reused
as the adapter idempotency key. Schema version, payload JSON, required columns and
trusted service venue are checked before the adapter is invoked. Unknown event
types and versions fail closed.

## Focused tests

From `backend`:

```sh
python -m unittest -v test_outbox_adapter_bridge test_offline_adapter
```

The new tests cover stable replay/deduplication, cross-venue rejection, unsupported
event types, unsupported schema versions, malformed payloads and incomplete rows.

## Explicit non-goals and remaining gates

This is not a dispatcher worker. It does not claim to acquire or renew a SQLite
lease, enforce lease-token compare-and-set fencing, persist attempt outcomes, apply
retry policy, or acknowledge durable delivery. The caller must pass a row already
claimed under the existing outbox lease protocol and a venue resolved from trusted
authorized service context. Current adapter is memory-only and has no network code.
No external POS, accounting, calendar, email or webhook provider is connected.

Next dependency: inspect the actual outbox claim/lease implementation and add a
transactionally fenced single-record dispatch operation with tests for stale lease
rejection and outcome persistence before any background worker is considered.
