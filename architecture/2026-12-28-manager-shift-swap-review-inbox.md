# 2026-12-28 — Manager shift-swap review inbox projection

## Scope
Add a read-only, offline SQLite projection for managers to find accepted shift-swap offers awaiting review. This is a separate increment from persisting the manager's approve/reject decision and from any later roster mutation.

## Contract and safeguards
- Requires an authenticated manager/owner/HR-manager principal, trusted venue and manager staff identity, and the explicit `staff.shift_swap.review` capability.
- Venue scope is derived only from the principal; no caller-supplied venue selector is accepted.
- Reads only `pending_manager` offers whose persisted payload agrees with the row and records recipient acceptance.
- Rejects malformed payloads, stale/mismatched roster revisions, missing participant/shift identifiers and timezone-naive acceptance timestamps.
- Returns only offer/shift IDs, participant staff IDs, captured roster revision, acceptance timestamp, and review state. It excludes contact details, notes, health, attendance and pay data.
- Marks offers involving the current manager as not reviewable by that manager; the store-level manager-review function independently enforces the participant restriction.
- Bounded result count (1–100); deterministic ordering; no writes, roster mutation, attendance effects, payroll effects or notifications.

## Verification
Focused local unittest: 7 tests passed for venue scoping, authorization/capability, participant conflict marking, malformed state, timestamp validation, bounded pagination and read-only behavior. Python bytecode compilation also passed. Repository-wide CI remains independently blocked by existing collection errors on the inspected develop head; this feature is not exposed over HTTP.

## Next dependency
Integrate this projection into a verified authenticated manager read boundary only after the repository's Python test collection is repaired and the session/CSRF/RBAC gates are verified. The subsequent shift-swap execution transaction remains blocked until a canonical shared roster CAS persistence adapter and same-transaction revalidation of availability, absence, qualification, station capacity, overlap and rest constraints exist.

No production data, employee communications, notifications, payroll changes, external services, deployment or spending are involved.
