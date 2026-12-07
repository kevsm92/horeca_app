# Operational analytics privacy review checklist

Status: pre-implementation control checklist for synthetic-data development. This is not a GDPR compliance determination or legal advice.

## Data minimization decisions

| Data class | Analytics need | Default handling |
|---|---|---|
| Venue identifier | Required to isolate aggregation | Resolve from authenticated server context; never trust request input |
| Operational event timestamp | Required for time windows and freshness | Retain source provenance; expose bucketed aggregates only |
| Employee identity | Needed only to deduplicate attendance sessions | Use transient internal identifiers during aggregation; do not return identifiers in KPI payloads |
| Shift assignment and station | Needed for coverage counts | Aggregate by venue/time; avoid small-cell station breakdowns that identify one person |
| Absence status | Not required for initial operational KPI dashboard | Exclude entirely; do not ingest diagnosis or reason |
| Wage/contract data | Not required for operational KPI dashboard | Exclude entirely |
| Customer/order detail | Not required for aggregate counts | Aggregate from authorized source; do not copy names, contact details, or item-level customer profiles |
| Payment detail | Only verified capture/refund totals may support captured-revenue metric | Aggregate integer cents; never expose payment credentials or processor tokens |

## Access and disclosure controls

1. Require authenticated manager authorization and server-derived venue membership on every read.
2. Apply tenant scope before aggregation and test cross-venue denial with synthetic fixtures.
3. Return only aggregate metrics. Keep employee-level punch correction and HR workflows in separate, more restricted domains.
4. Avoid station/role/time buckets that can single out a worker. Establish a documented minimum-cell policy before exposing granular breakdowns; until then omit such breakdowns.
5. Log privileged reads and configuration changes with actor, venue, action, and timestamp, but not metric payloads, session identifiers, or secrets.
6. Exports must be opt-in, permission-checked, scoped to a venue and time window, and reviewed for re-identification risk before implementation.

## Retention and deletion gates

- Do not create a second event store solely for dashboard charts. Prefer bounded queries over existing authoritative operational records.
- Do not retain per-employee derived analytics or chart snapshots by default.
- Define source-specific retention and deletion behavior with the venue's documented purpose and applicable legal obligations before production data is introduced.
- If pre-aggregates are later required, document fields, granularity, retention, deletion propagation, access policy, and whether a bucket can identify an individual.
- Test that removing or correcting a source event is reflected in subsequent recomputation; do not preserve stale derived personal data indefinitely.
- Keep synthetic fixtures clearly marked and separate from any future production environment.

## Required review before real-data use

- Record the purpose, lawful-basis assessment, controller/processor roles, recipients, and retention rationale with the responsible venue.
- Assess whether a DPIA is required; escalate to the responsible privacy professional where high-risk processing is plausible.
- Review employee transparency and applicable Belgian employment/privacy requirements before any workforce-derived analytics are enabled.
- Review small-group disclosure, export, backup, access-log and deletion risks.
- Obtain explicit approval for production data and verify the security gates independently. No production collection is authorized by this checklist.

## Development acceptance checks

- [ ] Aggregate responses contain no employee or customer direct identifiers.
- [ ] Absence reasons, diagnoses, wage rates and payroll fields are absent from analytics query paths.
- [ ] Cross-venue and non-manager reads are denied before aggregation.
- [ ] Small-cell breakdowns are withheld until a documented threshold policy exists.
- [ ] Logs contain no secrets or metric payloads.
- [ ] Recomputed aggregates reflect source corrections/deletions.
- [ ] Synthetic fixtures are visibly labelled and no real venue data is present.

No live endpoint, export, tracking, or deployment is authorized by this document.
