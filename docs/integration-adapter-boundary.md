# HORECA integration adapter boundary (offline-only)

Status: design increment, 2026-12-08. This document defines a safe contract for future POS, accounting, calendar, email and webhook adapters. It does not activate or contact any external service.

## Scope and trust boundary

The Python application remains the sole owner of domain state. Adapters are outbound/inbound translation boundaries, not alternate sources of authorization. Every operation must be initiated by an authenticated application workflow and carry a server-resolved venue identifier; never accept a venue identifier from an untrusted callback as proof of tenancy.

This contract is intentionally transport-neutral. The current repository README describes operational KPI logic as framework-neutral and explicitly says no public HTTP endpoint exists; therefore these contracts are not evidence of an implemented or deployable integration.

## Common contract

Each adapter exposes:
- `capabilities()`: static declared capabilities; no network activity.
- `validate_configuration(config)`: validates shape and secret references without connecting.
- `prepare(command, context)`: pure validation and canonical mapping; no side effects.
- `execute(command, idempotency_key, context)`: available only for explicitly enabled adapters; production implementations must be separately reviewed.
- `health()`: local configuration status only unless an operator explicitly invokes a separately approved diagnostic.

The context is constructed server-side and contains `venue_id`, `actor_id`, `correlation_id`, and an authorization decision. It must not be deserialized from arbitrary partner payloads.

## Canonical envelope

```json
{
  "schema_version": "1",
  "event_id": "synthetic-event-0001",
  "event_type": "order.accepted",
  "venue_id": "synthetic-venue-01",
  "occurred_at": "2026-12-08T12:00:00Z",
  "correlation_id": "synthetic-correlation-01",
  "payload": {}
}
```

The example is fictional. Event IDs are immutable. Consumers persist a venue-scoped idempotency receipt before applying effects. Duplicate delivery returns the original outcome and does not repeat an effect. Reject unsupported schema versions and malformed timestamps; preserve the original event for audit without treating it as trusted authorization.

## Provider-neutral adapter seams

| Adapter | Inbound/outbound boundary | Safe initial implementation |
|---|---|---|
| POS | import verified sales/orders; export menu/order mappings | deterministic fixture reader and serializer |
| Accounting | export approved journal/invoice summaries | CSV preview only; no submission |
| Calendar | roster availability and published shift projection | local ICS preview; no invitations or sync |
| Email | notification rendering and delivery request | render-to-outbox only; no SMTP/provider |
| Webhook | signed event delivery and receipt | local fake transport; signature verification tests |

## Reliability rules

1. Write domain changes and outbox records in one database transaction.
2. Give each outbox message a stable event ID and monotonically increasing attempt count.
3. Retry only transient failures with bounded exponential backoff and jitter; quarantine permanent failures.
4. Require receiver idempotency. At-least-once delivery is the contract; exactly-once network delivery is not promised.
5. Apply per-venue quotas and destination allowlists before any future network implementation.
6. Redact credentials and personal data from logs. Secrets are references to a future secret store, never committed values or plain-text config.
7. Do not let adapter errors roll back already committed domain facts; expose delivery state separately.
8. Keep all integrations disabled by default. No automatic discovery, connection test, account creation, OAuth flow, email, calendar invite, webhook or financial submission.

## Minimum tests before enabling any adapter

- Cross-venue event and receipt cannot be read or replayed across tenants.
- Duplicate event ID with same payload is idempotent; same ID with different payload is rejected and audited.
- Invalid signature, stale timestamp and unsupported schema are rejected.
- Retry exhaustion moves a message to quarantine without losing the source event.
- Secrets and personal fields are absent from logs and exported previews.
- Disabled adapter refuses execution even when a caller supplies configuration.
- CSV/ICS previews contain synthetic records only and escape spreadsheet formula prefixes.
- A failed external adapter cannot mark an order, invoice, shift or payment as completed.

## Release gate

No adapter may be connected until its data mapping, venue authorization, consent/legal basis where applicable, secret storage, destination allowlist, retention, incident handling, idempotency and focused tests are reviewed. Payment processing remains mocked; accounting and supplier actions remain previews. This document does not authorize public deployment or external communications.
