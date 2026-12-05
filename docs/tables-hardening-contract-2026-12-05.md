# Table occupancy hardening contract (2026-12-05)

Status: **architecture/test specification only**. The verified `develop` checkout exposed a repository README describing a framework-neutral `horeca_ops` KPI slice, but no discoverable application source, table domain module, test runner, or migration files. Do not infer that table hardening is implemented.

## Scope of this increment

Define the minimum domain invariants and focused regression cases for seating/occupancy. This does not implement a table API, alter frontend code, or expose an endpoint.

## Required invariants

1. **Physical inventory is authoritative.** A seating assignment references an existing physical table belonging to the same venue. A client-supplied venue identifier never establishes tenant scope.
2. **Capacity is physical, not visual.** The sum of active seated guests on a table must not exceed its recorded seat capacity. Floor-plan width/height are presentation metadata and cannot change seat capacity.
3. **Single active occupancy.** A physical table may have at most one active seating session unless an explicit, separately modelled multi-session/merge policy is approved. A session cannot be active on two tables simultaneously.
4. **Atomic assignment.** Assignment must validate venue, table existence, capacity, current occupancy and session state in one database transaction. Enforce uniqueness/locking at storage level; a read-then-write check alone is race-prone.
5. **No silent displacement.** Re-seating or releasing an occupied table is an explicit state transition with actor, timestamp and reason/audit provenance. Failed transitions leave the prior state unchanged.
6. **Capacity reductions are guarded.** A physical seat-capacity change below active guest count is rejected. Visual resizing remains independent.
7. **Tenant isolation is fail-closed.** Cross-venue table/session identifiers return a non-disclosing not-found/forbidden result and never mutate either venue.
8. **Money is integer minor units.** If table details aggregate orders, line extensions and totals use integer euro cents; no floating-point arithmetic.

## Transactional assignment outline

Within one transaction: resolve the authenticated actor's venue; load the session and table under that venue; assert session is eligible and not already seated; assert table is physically active and has sufficient free capacity; claim the table with a conditional update/unique active-occupancy constraint; create the assignment/audit event; commit. Any failed assertion rolls back all writes.

## Focused regression matrix (to implement with the actual domain module)

| Case | Expected result |
|---|---|
| Valid same-venue table with enough seats | Assignment succeeds once |
| Unknown or foreign-venue table/session | Rejected; no cross-tenant disclosure or write |
| Table already occupied | Second assignment rejected |
| Same session concurrently assigned to two tables | At most one transaction commits |
| Two sessions concurrently claim one table | At most one commits |
| Guest count exceeds physical seats | Rejected |
| Seat capacity reduced below active occupancy | Rejected |
| Visual dimensions changed | Physical capacity and occupancy unchanged |
| Assignment fails midway | Full rollback; no orphan assignment/audit event |
| Release then re-seat | Allowed only through explicit audited transition |
| Order total aggregation | Integer-cent exactness, including zero and large values |

Concurrency tests must use two independent database connections and a real transactional storage engine. SQLite tests should enable foreign keys and use an explicit write transaction; production-grade concurrency semantics must be revalidated if the storage engine changes.

## Release gates

- No public route until authenticated actor-to-venue resolution, RBAC, CSRF/origin policy (for cookie sessions), secret hygiene and negative tenant tests are verified.
- No production data; all fixtures synthetic.
- No deployment, external service, payment activation or additional spending.
- The table API remains deferred behind the mandated food/drink menu Python-to-React integration.

## Verification record

- Repository source inspection: README available on `develop`; candidate Python/API/table source paths and GitHub code search returned no matches.
- Automated tests: **not run** — no source/test harness was available to execute.
- Implementation status: **not implemented by this document**.
- Next dependency: recover/commit the actual table domain source and test harness, then encode these invariants as storage constraints and transactional tests before UI/API exposure.
