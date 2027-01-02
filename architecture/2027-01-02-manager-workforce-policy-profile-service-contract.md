# Manager-authorized workforce policy profile service contract — 2027-01-02

## Milestone and source baseline

This increment defines the next trust-boundary layer above the already-present `WorkforcePolicyProfileStore` and `resolve_workforce_policy`. It is deliberately a service contract, not an HTTP route and not a legal-compliance calculator.

Inspected develop head before this increment: `04e5675ba6502e29dba118eb8ff91e349a76c4bd`. Relevant existing components:

- `backend/workforce_policy_profile_store.py`: draft creation, version listing, approval persistence and immutable provenance.
- `backend/workforce_policy_resolution.py`: fail-closed profile selection by exact business, venue, worker category and shift date.
- `backend/manager_roster_access.py` and existing manager roster services: reference points for trusted manager capability checks.
- `backend/test_workforce_policy_profile_store.py`: persistence and resolver round-trip coverage.

The store explicitly requires its caller to authenticate and authorize the actor and derive tenant scope from trusted server state. No manager-authorized policy-profile service is present in the inspected source paths. This increment records that missing boundary and the required contract without exposing the persistence primitive.

## Service boundary

Proposed module: `backend/manager_workforce_policy_profiles.py`.

The service accepts a trusted actor context created by the authenticated application layer. It must not accept a client-created actor, business, venue, role or capability claim. Required trusted context fields:

- stable authenticated actor identifier;
- server-resolved business and venue membership identifiers;
- an explicit `workforce_policy.manage` capability granted for that exact venue;
- authentication/session assurance state supplied by the existing security boundary.

Reject absent, malformed, inactive or mismatched context before opening the policy store. The service derives `business_id`, `venue_id` and `reviewer_id` only from this context. Request payloads may contain policy identifier, version, effective dates, worker-category selectors, source identifiers and expected state/revision, but never override tenant or actor scope.

## Operations

### Create draft

- Require `workforce_policy.manage` for the trusted venue.
- Validate a positive version, canonical ISO dates, at least one unique worker category and at least one unique source identifier.
- Call `create_draft` with server-derived business and venue identifiers.
- Treat duplicate versions and SQLite constraint conflicts as a stable conflict response; do not retry as a new version automatically.
- Return only the created policy profile and its draft status.

### List versions

- Require the same venue-scoped capability.
- Call `list_versions` with exact server-derived business, venue and requested policy identifier.
- Return versions newest-first as supplied by the store. Do not merge profiles across venues or businesses.
- Do not expose source content or unrelated worker records; source identifiers are provenance references only.

### Approve draft

- Require an explicit approval capability. It may be the same capability only if the venue's role policy explicitly grants approval; otherwise use a separate `workforce_policy.approve` capability. Never infer approval from a generic staff/manager role label.
- Require an expected draft state and expected version. Re-read the exact profile inside the service before approval; stale or already-approved requests return conflict.
- Derive reviewer identity from the trusted actor context and timestamp from the server clock in UTC. Ignore client-supplied reviewer or approval timestamps.
- Generate a stable idempotency/event key from the authenticated request scope and operation identifier. Replays return the original approved profile only when the persisted event and profile provenance match exactly; mismatched reuse is a conflict.
- Invoke the store's atomic `approve` method. Keep the profile transition and append-only approval event in one SQLite transaction.
- Never edit or withdraw an approved profile in place. A changed rule requires a new version and a new human review.

### Resolve for a roster assessment

- Require the caller to have permission to read the relevant roster/policy assessment.
- Derive business and venue from trusted membership state. Resolve only the explicitly supplied, already-authorized worker category and the relevant shift date.
- Load only exact-tenant profiles and call `resolve_workforce_policy`.
- Preserve `needs_qualified_review` and the resolver's reason; never coerce missing, overlapping, unapproved or unproven profiles into a pass.
- Return policy ID, version and source IDs with the result. Do not claim legal compliance or automatically reject shifts, deduct pay, score workers or initiate discipline.

## Stable failure mapping

| Condition | Service result |
|---|---|
| No authenticated actor / invalid session | Authentication required; no store call |
| Missing capability or membership | Forbidden; no store call |
| Tenant context absent or internally inconsistent | Fail closed; no store call |
| Invalid request shape/date/version | Validation error |
| Duplicate version, stale state, duplicate approval or idempotency mismatch | Conflict |
| Exact profile not found | Not found (do not probe another tenant) |
| Resolver has no applicable or unambiguous approved profile | `needs_qualified_review` |
| SQLite unavailable / transaction failure | Generic service unavailable; no database details in response |

Do not reveal whether a profile exists in another venue. Log a minimal security event with actor, tenant, operation and outcome, but not policy contents or personal employee data.

## Focused tests required before implementation is accepted

1. Unauthenticated and expired-session contexts never call the store.
2. Missing capability, wrong-venue capability and inactive membership fail before storage access.
3. Client-supplied business, venue, reviewer and timestamp fields are ignored or rejected; trusted context always wins.
4. A manager can create/list only profiles for the manager's exact venue.
5. Cross-business and cross-venue list/read attempts disclose no existence information.
6. Only a specifically authorized approver can approve; ordinary manager access alone is insufficient unless an explicit grant says otherwise.
7. Approval timestamp is generated server-side and normalized to UTC.
8. Concurrent approval attempts yield exactly one transition and one append-only approval event.
9. Idempotent replay returns the same result; key reuse with different policy/version payload conflicts.
10. Stale draft state/version and already-approved profiles conflict without mutation.
11. Incomplete/overlapping policy profiles remain `needs_qualified_review`.
12. No service operation writes payroll, health, absence, penalty, employee score or disciplinary data.

Use synthetic actors and profiles. Add service tests under `backend/test_manager_workforce_policy_profiles.py` and run the focused module plus the repository Python CI workflow. Until that is done, the persistence primitives remain internal and no policy-management HTTP endpoint should be mounted.

## Legal, privacy and operational guardrails

Belgian working-time requirements depend on the applicable worker category, joint committee/collective agreement, contract, work regulations, valid derogations and effective dates. This service manages provenance and access only; it does not determine the correct legal content. Qualified review is required before any configured profile is used for legal-limit alerts, overtime, earnings or payroll exports. No health diagnosis, personal contact, bank, credential or disciplinary information belongs in this service.

## Completion status and next dependency

Completed in this increment: source inspection and a precise manager-authorized service contract, including trusted tenant derivation, capability separation, approval idempotency, failure mapping and focused acceptance tests.

Not completed: executable service, tests, HTTP integration or legal validation. No test result is claimed for this documentation-only increment. Next implementation dependency is the pure-Python service and its focused tests; only after those pass should an authenticated route adapter be considered.
