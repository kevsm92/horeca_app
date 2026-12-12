# Offline fake adapter v1 — implementation note

Date: 2026-12-08
Branch: develop
Status: implemented local-sink prototype; not a production integration

## Delivered increment

`backend/offline_adapter.py` implements a deterministic in-process adapter boundary with explicit capabilities, trusted venue binding, immutable envelope type, canonical-payload idempotency, changed-payload conflict detection, sensitive-field rejection, and an explicit `unsupported` result. The sink is memory-only. `verify()` deliberately returns `unknown`; local capture is not external business completion.

## Focused tests

Run from `backend`:

```sh
python -m unittest -v test_offline_adapter
```

Tests cover stable replay, changed-payload conflict, cross-venue rejection, unsupported-operation no-op, sensitive payload rejection and missing idempotency key.

## Boundaries and next dependencies

This module does not claim atomic outbox persistence, retry scheduling, durable deduplication, authentication, or an external provider connection. The caller must pass venue scope derived from its authenticated service context; this in-memory check is not a substitute for route authorization. Next increment: adapt a single existing outbox event to this interface inside its existing transaction/claim boundary, retaining lease fencing and bounded retry policy. Keep egress disabled and use synthetic fixtures only.
