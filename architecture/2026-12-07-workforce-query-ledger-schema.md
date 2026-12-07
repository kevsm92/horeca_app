# Workforce analytics query-ledger persistence slice (2026-12-07)

Status: SQLite design increment; offline/synthetic only. This schema is not yet a migration and must not be treated as an active enforcement control.

## Purpose

Persist the minimum metadata needed to detect repeated or overlapping workforce analytics requests across process restarts. The ledger records decisions, not employee-level results. It complements (and does not replace) canonical-period allowlists, small-cohort suppression, complementary suppression, authentication, manager authorization and server-derived venue scope.

## Proposed SQLite schema

```sql
CREATE TABLE workforce_analytics_query_ledger (
    id              INTEGER PRIMARY KEY,
    venue_id        TEXT NOT NULL,
    actor_id        TEXT NOT NULL,
    metric_key      TEXT NOT NULL,
    period_key      TEXT NOT NULL,
    policy_version  TEXT NOT NULL,
    decision        TEXT NOT NULL CHECK (
        decision IN (
            'allowed',
            'denied_overlap',
            'denied_budget',
            'suppressed_small_cohort',
            'suppressed_complementary'
        )
    ),
    requested_at    TEXT NOT NULL,
    expires_at      TEXT NOT NULL,
    CHECK (length(venue_id) > 0),
    CHECK (length(actor_id) > 0),
    CHECK (length(metric_key) > 0),
    CHECK (length(period_key) > 0),
    CHECK (length(policy_version) > 0)
);

CREATE INDEX workforce_query_ledger_lookup
    ON workforce_analytics_query_ledger
       (venue_id, actor_id, metric_key, requested_at);

CREATE INDEX workforce_query_ledger_expiry
    ON workforce_analytics_query_ledger (expires_at);
```

## Write and read invariants

1. The application derives `venue_id` and `actor_id` from the authenticated server context. Request parameters must never populate either field.
2. Insert the decision in the same request path that evaluates the query policy. A failed ledger write fails closed for workforce trend disclosure; it must not fall back to an untracked query.
3. Use a single database transaction for overlap/budget evaluation and ledger insertion. Serialize competing decisions per venue/actor/metric (or use an equivalent SQLite write-lock strategy) so concurrent requests cannot both pass a budget check.
4. Only fixed, versioned `metric_key` and `period_key` values are accepted. Custom date ranges and arbitrary employee/role/station filters remain unavailable until separately reviewed.
5. The ledger stores no query result, staff name, staff identifier, punch event, absence category, diagnosis, wage, or free-text filter.
6. Denied and suppressed decisions are recorded with the same minimal metadata as allowed decisions. Do not record raw request bodies or session tokens.
7. Apply a documented, configurable retention period to ledger metadata. Expiry cleanup must be venue-scoped and must not silently shorten the approved retention schedule. Access to the ledger is restricted to the privacy/security service role, not ordinary manager reporting.
8. Keep live operational headcount and roster access outside this trend-query budget so shift operations are not degraded.

## Concurrency and failure tests required before implementation

- Two simultaneous requests at the edge of a query budget cannot both consume the final allowance.
- Two simultaneous overlapping requests cannot both be allowed.
- A ledger write failure returns a safe unavailable/denied result and exposes no metric value.
- Venue A's ledger rows never affect Venue B's decision.
- Client-supplied venue, actor, policy version or threshold values are ignored/rejected.
- Expired rows are removed only according to the configured retention job.
- Ledger records contain only the metadata columns above.
- Live staffing endpoints are not subject to this trend-only query budget.

## Rollout boundary

Do not wire this schema into a public HTTP route yet. The Python HTTP/session/CSRF/RBAC/tenant-isolation gates and transaction-level concurrency tests must be verified first. Implement as a migration plus repository service only after the actual SQLite connection/migration conventions are inspected. Keep the application local/offline, synthetic and €0 until those gates and hosting constraints are independently verified.

## Relationship to existing controls

- `backend/manager_workforce_privacy.py`: per-bucket small-cohort suppression.
- `backend/workforce_complementary_suppression.py`: prevents a visible total revealing a suppressed component.
- `architecture/2026-12-07-manager-dashboard-privacy.md`: aggregate minimization and source provenance.
- `architecture/2026-12-07-workforce-query-differencing-controls.md`: canonical periods and repeated-query threat model.

This increment makes the persistence boundary concrete; it does not claim that query differencing is already prevented in a running service.
