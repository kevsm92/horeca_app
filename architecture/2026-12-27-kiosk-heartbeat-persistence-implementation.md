# 2026-12-27 — Kiosk heartbeat SQLite persistence increment

## Scope and baseline

Implements the first code slice under the 2026-12-26 kiosk heartbeat contract and persistence proposal. The existing venue-bound kiosk registry is reused; this adds only heartbeat storage and a focused test module. It does not add a route, polling process, device integration, manager read model, or employee attendance behavior.

## Implementation

- backend/kiosk_heartbeat_store.py adds idempotent SQLite schema setup for latest heartbeat state and a receipt ledger.
- The write command accepts only an authenticated registry principal, then re-reads the device row under BEGIN IMMEDIATE and verifies venue, enabled state and credential generation.
- Server-supplied receipt time is authoritative. Optional device time is retained as diagnostic metadata only.
- Health and diagnostic values are allowlisted; client version is bounded.
- Sequenced heartbeats reject regressions; same sequence plus same normalized payload is idempotent; same sequence plus different payload conflicts.
- Latest state and receipt are written in one transaction. No attendance, break, roster, absence, wage or employee record is read or changed.
- No staff identifier, credential, arbitrary diagnostic text, IP address, GPS, camera state or request header is stored.

## Focused tests added

backend/test_kiosk_heartbeat_store.py contains nine SQLite unit tests for schema idempotence, registry-derived venue/device scope, duplicate replay, sequence conflict/regression, server-vs-device timestamp separation, revoked/stale credential generation, malformed inputs and absence of employee/attendance fields.

Expected local command from repository root:
python -m unittest -v backend.test_kiosk_heartbeat_store

## Verification status

- Source and test files were fetched back from the remote develop branch after writing.
- GitHub Actions Python Tests run 992 (push for test commit 43993b0bc84c45d54d5ba15e106763e52b060dca) completed with failure. The repository-wide pytest invocation stopped during collection with 144 import errors; representative errors are ModuleNotFoundError for backend modules imported by bare sibling names (for example attendance_correction_decision and break_correction_requests). This is the existing collection/import-root blocker, not evidence that the new focused tests themselves failed or passed.
- The new focused test module was not independently executed in this environment. No passing test result is claimed.
- The new store is domain/storage-only. Its caller must authenticate through the existing registry; no public endpoint or deployment is authorized.

## Next dependencies

1. Repair the repository-wide pytest import-root/collection configuration or provide a separately verified focused test invocation, then run this module.
2. Add the separate manager-only freshness projection (online, stale, never_seen, revoked, unknown) with explicit capability and venue checks.
3. Add bounded receipt pruning without touching immutable kiosk lifecycle audit.
4. Only after session, CSRF, venue authorization and service-boundary review, consider an authenticated internal route.

Synthetic kiosk metadata only. €0 additional spend; no hardware, external services, real staff data, or production deployment.
