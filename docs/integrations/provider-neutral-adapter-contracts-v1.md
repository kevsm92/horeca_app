# Provider-neutral integration adapter contracts v1

Status: design contract; no provider connected
Date: 2026-12-08
Target branch: develop
Budget boundary: €0; synthetic fixtures only

## Purpose and scope

Define a common boundary for POS, accounting, calendar, email and outbound webhook integrations. This document does not activate integrations, create credentials, send messages, submit transactions, or imply that an adapter implementation exists. All current adapters are offline fakes.

## Shared contract

Each adapter exposes:
- `provider_key`: stable internal identifier, never a secret.
- `capabilities()`: explicit supported operations; unsupported operations fail closed.
- `health()`: `available | degraded | unavailable | not_configured`, checked-at timestamp and safe diagnostic code.
- `execute(command, idempotency_key)`: typed result `accepted | completed | retryable_failure | permanent_failure | unsupported | unknown`; transport acceptance is not business completion.
- `verify(external_reference)`: optional reconciliation read; absence of verification remains explicit.
- `close()`: releases local resources.

Commands carry an internal tenant/venue scope resolved by the caller's authorized domain service, schema version, correlation ID and idempotency key. Adapters must not accept caller-supplied tenant scope as authority or log credentials, payment data, message bodies, or unnecessary personal identifiers.

## Domain-specific boundaries

| Domain | Allowed prototype capability | Explicitly excluded |
|---|---|---|
| POS | Import synthetic order/status fixtures; map external identifiers | Real order submission, menu publication, payment capture |
| Accounting | Export synthetic journal preview and validate mapping | Posting entries, invoices, tax filings, bank access |
| Calendar | Read/write in-memory synthetic event fixture | Connecting personal calendars, inviting real attendees |
| Email | Render and capture a message in a local test sink | SMTP/API delivery, customer or staff communications |
| Webhooks | Sign and enqueue synthetic event into an in-memory sink | Public callback endpoints, external delivery, arbitrary URLs |

## Reliability and integrity invariants

1. Idempotency key is unique within tenant, adapter and operation; same key and canonical payload returns the original outcome.
2. Reuse with a different payload is rejected as conflict; it never executes a second side effect.
3. Persist an outbox record in the same database transaction as the originating domain change. Dispatch is at-least-once; consumers deduplicate by immutable event ID.
4. Retry only classified transient failures, with bounded attempts and backoff. Permanent, unsupported and ambiguous outcomes are not retried automatically.
5. An ambiguous timeout is `unknown`, not failure or success; reconcile before retrying a potentially duplicated side effect.
6. Record attempt timestamps, outcome code, adapter version, correlation ID and safe error class. Apply retention and access controls to operational logs.
7. Adapter failures do not roll back committed internal business facts; surface pending/reconciliation state.
8. Currency uses integer minor units plus ISO currency; timestamps are timezone-aware instants with source timezone retained where relevant.

## Security and privacy gates

- Adapter invocation is server-side only and follows authenticated route authorization and server-derived tenant/venue scope.
- Secrets, if ever introduced after separate approval, belong in a managed secret store; never in source, fixtures, logs or client bundles.
- Egress is deny-by-default. A real destination requires explicit provider, endpoint, data-category, retention, lawful-basis and cost review.
- Webhook signing requires per-destination secret rotation, timestamp tolerance, replay protection, payload minimization and endpoint allowlisting. No arbitrary user-supplied URL fetches.
- Email/calendar payloads require recipient authorization and preview/approval; this prototype does not deliver.
- No payment adapter is enabled. Payment processors remain simulated and no payment credentials are collected.

## Minimum contract test matrix

Run against every offline fake before adding any real implementation:
- explicit capabilities; unsupported operations return `unsupported` without side effects;
- same idempotency key + same payload is stable; same key + changed payload conflicts;
- transient failures are bounded; permanent failures are not retried;
- timeout/unknown is not reported completed and requires reconciliation;
- tenant scope comes from trusted service context; cross-venue access is denied;
- outbox creation is atomic with the originating change; duplicate delivery is harmless;
- malformed schema versions, naive timestamps and invalid currency amounts are rejected;
- logs/errors contain no credentials or unnecessary personal data;
- synthetic records and in-memory/local sinks only; network access disabled.

## Activation checklist (not approved by this document)

A future adapter requires separate review and explicit authorization for provider selection, free/non-metered cost assurance, data-processing terms, security threat model, secret handling, minimization, retention, operational ownership, reconciliation, failure recovery and tests. Until every gate is verified, status remains `not_configured` and no external network call is permitted.

## Current implementation status and dependencies

This is a specification only. No Python adapter code, HTTP route, credentials, external account, live connection or integration test execution is claimed. Next dependency: inspect the current develop tree and add a common Python protocol plus offline fake adapter tests, then integrate transactional outbox dispatch without enabling network egress.