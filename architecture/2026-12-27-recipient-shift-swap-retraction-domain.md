# 2026-12-27 — Recipient shift-swap acceptance retraction: domain slice

Status: pure domain transition and focused unit tests added. This is not transactional persistence or an HTTP endpoint.

## Delivered
- The named recipient can retract an accepted offer only while its status is `pending_manager`.
- The transition requires authenticated same-venue recipient identity, exact integer roster revision, actor provenance, timezone-aware timestamp, and a retraction time no earlier than the recorded acceptance.
- Original acceptance evidence remains intact; a separate recipient-retraction record is added and the projected status becomes `recipient_retracted`.
- The transition explicitly leaves roster assignments, attendance, payroll and notifications unchanged.

## Safety boundary
The function is a deterministic domain projection only. Before exposing it, persist an append-only event and make it atomic with manager review (SQLite `BEGIN IMMEDIATE` or equivalent compare-and-swap). The persistence layer must reject replay/conflicting event-ID reuse and manager review must re-read canonical event state inside its transaction. No notification or roster mutation is authorized by this increment.

## Focused tests added
Five tests cover successful retraction/history preservation, recipient/venue/authentication boundary, status/revision guards, timestamp/provenance validation, missing actor and repeat rejection. CI is the repository's Python 3.12 pytest workflow; no local execution is claimed in this run.

Synthetic identities only. No live API exposure, staff notifications, payroll effects, or external spending.
