# Workforce policy profile persistence — 2027-01-02

## Scope

Add the persistence prerequisite identified by the 2027-01-02 fail-closed policy resolver milestone: versioned, business/venue-scoped policy profiles with explicit worker-category and source-reference rows, and immutable approval provenance. This does not calculate legal limits, overtime, pay, or compliance outcomes.

## Storage contract

- A profile version is uniquely identified by (policy_id, version) and carries an explicit business and venue scope plus inclusive effective dates.
- Worker categories and source identifiers are normalized child rows; both are required before approval.
- A draft may be created once. Approval is a single transition that records reviewer and UTC-normalized timestamp together with a separate approval event in one SQLite transaction.
- Approved profiles and their category/source provenance cannot be edited or deleted. A changed rule requires a new version; no retroactive mutation is supported.
- Reads require exact business, venue, policy ID and version filters. The returned shape is compatible with resolve_workforce_policy.
- Store methods are persistence primitives only. The caller must authenticate and authorize the actor and derive tenant scope from trusted server state. No HTTP endpoint or direct employee access is added.

## Tests

Focused synthetic tests cover resolver-compatible round-trip, successful approval and UTC normalization, immutable profile and append-only approval event, duplicate version, cross-venue read isolation, duplicate approval, invalid dates/categories/sources, naive timestamps and approval-event provenance mismatch. A final integration test feeds the persisted approved profile to the existing resolver. The focused module has 8 tests.

## Legal and privacy boundary

The profile is configuration metadata, not proof that a venue or worker is compliant. Rule content and source applicability still require qualified review of the applicable Belgian joint committee, collective agreements, work regulations, worker category, effective dates and any derogations. No health/absence, payroll, bank, credential or personal contact data is stored here. Employee schedule and time data remain separately permissioned.

## Next dependency

Build a manager-authorized service around this store: authenticate the actor, derive business and venue from trusted session/membership state, enforce an explicit policy-management capability, and use expected revisions/idempotency for approval. Keep the current resolver advisory-only until that service and legal-source validation exist.
