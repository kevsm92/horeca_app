# 2026-12-08 — Inbound webhook verification boundary v1

Status: design-only; no inbound endpoint, provider, credential, or network listener enabled
Target: `develop`
Cost/data boundary: €0; synthetic fixtures only

## Scope

This increment defines the trust boundary for a future provider-originated webhook. It complements the existing outbound adapter contract; it does not implement a public receiver or authorize any provider connection. Until the complete API security gate is met, inbound webhook delivery remains disabled.

## Trust model

A webhook is untrusted input even when its transport is HTTPS. The receiver must not infer venue identity, permissions, or business truth from JSON fields supplied by the sender.

A future route must be bound to a pre-registered integration installation:
- installation ID is resolved from a server-side route key or opaque identifier;
- installation maps to exactly one venue and one provider identity;
- the secret is loaded server-side from an approved secret store;
- venue scope is derived from that installation record, never from payload fields;
- allowed event types and schema versions are an explicit per-installation allowlist.

The URL identifier is routing metadata, not authentication. It must not contain a secret and must be high entropy if it is difficult to avoid exposing it in logs.

## Verification sequence

1. Enforce HTTPS at the trusted edge and reject oversized bodies before buffering.
2. Read the exact raw request bytes once; verify the provider's documented signature over those exact bytes. Never parse and re-serialize JSON before signature verification.
3. Enforce a bounded timestamp tolerance using a trusted server clock. Reject missing, malformed, or stale timestamps.
4. Compare signatures in constant time. Support a bounded key-rotation window only when both key IDs are registered to the same installation.
5. Reject unknown key IDs, event types, schema versions, content types, and malformed envelopes.
6. Only after signature verification, parse the body and validate its schema and size/depth limits.
7. Derive venue and provider from the registered installation; reject payload attempts to override either.
8. Insert a durable receipt keyed by (installation_id, provider_event_id) under a uniqueness constraint. Same ID + same body digest is an idempotent duplicate; same ID + different digest is a security conflict.
9. Persist the verified receipt and internal outbox event atomically. Acknowledge only after durable commit.
10. Process business effects asynchronously through the existing venue-scoped outbox/lease boundary. Never execute arbitrary commands directly in the HTTP request.

## Replay, duplicate, and failure semantics

- A valid replay inside the timestamp window is still blocked by durable event-ID deduplication.
- An expired signature is rejected; it is not queued for later verification.
- A repeated event ID with a different canonical body digest is quarantined for authorized review and emits a sanitized security event.
- A transient storage failure returns a retryable server response; it must not acknowledge an event that was not durably recorded.
- A duplicate already committed receipt may receive a successful duplicate acknowledgement, but must not create another domain effect.
- A downstream processing failure does not invalidate the verified receipt. It remains visible in the outbox/dead-letter workflow and is not reported as business completion.

## Data minimization and observability

Persist only installation ID, provider event ID, event type/version, receipt time, signature key ID, body digest, processing state, and the minimum allowlisted payload needed for the domain event. Do not retain raw bodies by default. If forensic retention is separately justified, encrypt it, restrict access, set a short documented retention period, and exclude it from routine logs.

Logs may include a correlation ID, installation ID, outcome code, and safe failure class. Never log signatures, secrets, full payloads, authorization headers, payment data, or unnecessary staff/customer identifiers.

## Required negative tests before any route is enabled

- invalid signature, modified body, unknown key ID, and wrong provider identity;
- missing/stale/future timestamp and replayed valid event;
- payload venue mismatch and cross-venue installation mapping;
- duplicate event ID with same digest (one receipt/effect) and changed digest (conflict/quarantine);
- unsupported event/schema version, oversized body, excessive JSON nesting, malformed encoding;
- storage failure before commit (no acknowledgement and no partial receipt/outbox);
- duplicate delivery after commit (no second effect);
- secret rotation overlap and retired-key rejection;
- request flood/rate-limit behaviour without leaking whether an installation secret is valid.

Tests must use fixed synthetic secrets and payloads, no live provider calls, and no real personal data.

## Activation gates

Do not implement or expose this receiver until authenticated API sessions, route authorization, server-derived tenant isolation, CSRF/origin policy for browser routes, secret hygiene, request throttling, audit/retention controls, and the relevant negative tests are verified. Provider-specific signature semantics and retry rules must be checked against current official documentation before implementation. A generic HMAC assumption is not a substitute for provider-specific verification.

No real integration, external communication, deployment, or spending is authorized by this document.
