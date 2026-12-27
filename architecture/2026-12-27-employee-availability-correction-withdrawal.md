# 2026-12-27 — Employee withdrawal of pending recurring-availability corrections

Adds a venue- and employee-scoped withdrawal marker for a pending correction request. Employees can withdraw their own pending proposal; the original request remains immutable and retained. The withdrawal record is append-only and exact event replay is idempotent.

Manager review checks the withdrawal marker within its SQLite write transaction and rejects a withdrawn proposal. The proposal's original status is not rewritten, preserving submission provenance.

Safeguards: authenticated principal-derived venue and employee IDs; cross-venue and cross-employee denial; pending-only withdrawal; BEGIN IMMEDIATE transaction; event-ID collision rejection; append-only database triggers; no notification, roster mutation, attendance inference, payroll effect, or external integration.

Verification: seven isolated SQLite unit tests passed for own withdrawal, original proposal preservation, replay/collision, tenant/employee isolation, reviewed-request rejection, manager review blocking, append-only enforcement, and auth/timestamp validation.

Limits: domain/persistence only, no HTTP route or frontend control. Integrate only behind authenticated employee self-service and manager review APIs after session/CSRF/RBAC gates. Synthetic identities only; no deployment or spending.
