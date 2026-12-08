# Offline integration adapter contract (2026-12-08)

Status: design contract only; no provider credentials, network calls, external accounts,
or delivery workers are enabled. This document is not evidence that an adapter is
implemented or that an external system accepted an event.

## Scope

Define one provider-neutral boundary for future calendar, email, POS, accounting and
webhook integrations. Each adapter is opt-in and disabled by default. Current
development and tests must use an in-process fake transport only.

## Event envelope

An outbox record carries:

- `event_id`: stable UUID generated once by the originating transaction.
- `event_type` and `schema_version`: allow-list values, never arbitrary class names.
- `venue_id`: trusted server-side tenant identifier; never accepted from an untrusted
  delivery request as authority.
- `occurred_at`: UTC RFC 3339 timestamp from the server.
- `aggregate_type`, `aggregate_id`, and monotonic `aggregate_version`.
- `payload`: minimal, versioned data required by the receiving integration.
- `correlation_id`: opaque trace identifier, not a credential.

Do not place session tokens, secrets, payment credentials, health data, or unnecessary
staff/customer personal data in the envelope. Prefer opaque internal references where
the receiver can resolve authorized details separately.

## Adapter boundary

A future adapter accepts a validated immutable envelope and returns one of:
`accepted`, `retryable_failure`, or `permanent_failure`, plus a sanitized
provider-neutral diagnostic code. It must not mutate the source business aggregate.
The adapter receives credentials through a secret provider at runtime; credentials
must never be stored in source, event payloads, logs, or test fixtures.

## Delivery invariants

1. Outbox insertion is in the same database transaction as the business change.
2. Delivery is at-least-once; consumers deduplicate on `event_id`.
3. A retry reuses the same event ID and payload. Backoff is bounded and jittered.
4. Permanent failures move to a quarantined/dead-letter state requiring authorized
   operator review; they are never silently discarded or reported as delivered.
5. A stale worker cannot overwrite a newer claim: use a lease token and compare-and-set
   state transition.
6. Tenant identity is checked again at adapter dispatch; no cross-venue batching unless
   an explicitly authorized adapter contract proves isolation.
7. Delivery status is distinct from business completion. A failed email or webhook
   must not roll back a completed reservation, order, or roster publication.
8. Logs contain event ID, adapter ID, state, attempt number and sanitized error code,
   not payload contents or secrets.

## Safe mock contract

The first implementation should be an in-memory fake transport with deterministic
responses for accepted, retryable and permanent failure. Tests must prove stable
idempotency keys across retries, bounded retry exhaustion, dead-letter visibility,
lease conflict rejection, payload redaction, and venue-bound dispatch. It must not
perform DNS, HTTP, SMTP, calendar API, POS, accounting or webhook network activity.

## Release gates

Before any real adapter is enabled: authenticated service identity, explicit
venue-scoped authorization, secret hygiene/rotation, outbound destination allow-list,
SSRF protections, TLS verification, request signing where supported, replay protection,
rate limits, data minimization, retention, audit trail, consent/legal basis where
applicable, and negative tenant-isolation tests. Review provider pricing and billing
risk separately; €0 policy forbids enabling any paid or metered path.

## Current limitation and next increment

The accessible repository evidence for this run confirms the project-level safety
policy and a framework-neutral operational KPI slice, but did not expose a source
tree listing or the adapter implementation paths. Therefore this increment records
the contract only; it does not claim executable adapters or tests. Next, inspect the
actual outbox/domain modules and implement the in-memory fake transport with focused
failure/idempotency tests before considering any external connector.
