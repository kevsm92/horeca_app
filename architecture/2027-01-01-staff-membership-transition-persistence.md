# Venue membership transition persistence — 2027-01-01

## Delivered increment

Added a Python/SQLite persistence primitive for explicit staff membership state transitions. It builds on the venue-scoped membership store and is deliberately not exposed as an HTTP route.

Supported transitions:
- pending → active, suspended, ended
- active → suspended, ended
- suspended → active, ended
- ended is terminal

Each accepted transition uses an immediate SQLite write transaction, checks the expected revision, increments the revision, and appends an actor-attributed event. Event IDs act as idempotency keys; a matching replay is accepted only while the event's resulting revision is still current. Reuse for another request or replay after a later transition fails closed.

Suspension and ending require a controlled reason category. Timestamps must be timezone-aware and are normalized to UTC. Reads and writes require explicit business and venue scope parameters.

## Security and integration boundary

This module does not authenticate or authorize callers. A service layer must resolve the principal, exact capability, business and venue from trusted server state before calling it. It does not revoke sessions, credentials or role grants and must not be used as a staff transfer/offboarding endpoint until those revocations are integrated atomically. No employee contact, health, payroll or credential fields are stored. No HTTP exposure or deployment is included.

## Focused tests

Seven tests cover activation/event append, stale revision rollback, current-result idempotent replay, event-ID misuse, terminal ended state, timezone/reason validation and cross-scope denial. Tests use synthetic identities only.
