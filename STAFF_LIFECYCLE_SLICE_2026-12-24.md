# Staff lifecycle slice — 2026-12-24

Implemented offline SQLite domain slice using synthetic identifiers only.

- Manager/owner-only, venue-scoped creation of pending staff records.
- Explicit transitions: pending → active/offboarded; active → suspended/offboarded; suspended → active/offboarded. Offboarded is terminal.
- Optimistic revision checks and append-only lifecycle events with actor and UTC-normalized timestamp.
- Focused tests cover onboarding, audit provenance, terminal offboarding, stale revisions, tenant isolation, role/auth rejection, timezone-aware timestamps and append-only enforcement.

This does not create credentials, grant roles, revoke sessions, modify shifts, send messages, store contracts/pay data or infer attendance. It is not connected to an HTTP route or identity provider. Lifecycle status alone does not revoke access.

Next dependency: connect status transitions to the trusted staff identity/session layer so suspension/offboarding can revoke access atomically. Keep all fixtures fictional until HR privacy and access controls are reviewed.
