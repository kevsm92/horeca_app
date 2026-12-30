# Weekly roster publication validation contract v1

Date: 2026-12-30
Branch: develop
Status: implementation-ready domain contract; not an enabled API or legal compliance determination.

## Scope

Define one deterministic validation pass for a manager's proposed weekly roster before publication. This is distinct from employee availability and swap requests: it evaluates the complete proposed roster snapshot and returns actionable findings without silently changing shifts. It is intentionally framework-neutral because no executable Python HTTP/authentication or roster mutation implementation was verified in the inspected repository material.

## Inputs and trust boundary

The validator receives a server-loaded roster draft, its expected revision, the server-resolved business and venue, venue timezone, active employment episodes, effective venue-scoped role/station grants, station requirements, and explicitly approved venue rule configuration. It must not trust client-supplied employee eligibility, venue identity, current revisions, attendance, or legal rule outcomes.

Every referenced shift, employee episode, station and rule configuration must belong to the same authorized venue/business context. Missing or ambiguous context fails closed. The validation operation is read-only and must not publish, notify, punch attendance, or write payroll data.

## Validation classes

Return structured findings with stable code, severity, affected shift/employee/station references, human-readable explanation, source revision and whether the finding blocks publication.

1. **Structural errors (blocking):** invalid timestamps, end not after start, invalid timezone, missing required references, duplicate shift identifiers, invalid shift state, or malformed role/station assignment.
2. **Assignment conflicts (blocking):** overlapping shifts for the same employment episode, duplicate assignment to the same shift, inactive/offboarded episode, cross-venue reference, or missing effective capability/qualification where the venue has configured it as mandatory.
3. **Coverage gaps (normally review-required):** station/role/time intervals below the venue's configured minimum coverage. Report exact local interval, timezone, required count and assigned count. Do not invent demand or treat unconfigured staffing targets as zero.
4. **Availability conflicts (review-required by default):** accepted employee availability request intersecting a proposed shift. The manager must explicitly override with a reason; pending or declined requests are not silently treated as accepted.
5. **Working-time / rest checks (review-required unless a validated venue rule explicitly makes them blocking):** evaluate only rules configured for the actual employer, employee category, applicable joint committee/CBA, work regulations and effective dates. An unknown or unconfigured legal rule returns NOT_CONFIGURED / HUMAN_REVIEW, never PASS.
6. **Data freshness (review-required):** stale roster revision, changed employment/grant data, or stale rule configuration. Re-run validation against current server state before publish.

## Legal-rule configuration boundary

Do not hardcode one universal daily maximum, weekly maximum, minimum shift duration, break rule, night-work rule, overtime threshold or rest interval. Belgian FPS Employment material states general rules and sectoral/other derogations; PC 302 and the employee's actual category, collective agreements, work regulations and individual arrangements matter. A qualified reviewer must map each applicable source into versioned venue/employer configuration before automated blocking is enabled.

Each configured rule records: opaque rule ID, jurisdiction/source reference, applicable employer/venue and worker categories, effective-from/to dates, version, evaluator identifier, parameters, reviewer/approver, approval timestamp and review-due date. Preserve prior versions. A rule change invalidates prior validation results. Legal interpretation is outside this validator's authority.

## Validation response

Return:
- roster revision and validation ID;
- evaluated-at UTC timestamp and venue-local timezone;
- data/rule revisions used;
- findings array (including explicit NOT_CONFIGURED outcomes);
- summary counts by severity;
- decision: BLOCKED, REVIEW_REQUIRED, READY_FOR_MANAGER_CONFIRMATION, or STALE.

READY_FOR_MANAGER_CONFIRMATION means only that configured technical checks found no blocking issue. It is not a legal-compliance certificate or a guarantee of safe staffing.

## Publish transaction requirements

Publication must re-check the expected roster revision and all source revisions inside the same database transaction that changes draft state to published. Use compare-and-swap / optimistic concurrency. If any revision changed, return CONFLICT and leave the roster unchanged. Re-run blocking checks from trusted database state inside the transaction or prove that the validation ID is bound to exactly those immutable revisions.

A successful publication writes an append-only audit event with actor, venue, roster revision, validation ID, timestamp, and explicit manager confirmation. No partial publication. Duplicate requests use an idempotency key and return the original result. A failed audit write rolls back publication. Notifications remain disabled/mock-only.

## Focused acceptance tests required before implementation

- Cross-venue shift, employee, station or rule references are rejected without revealing foreign records.
- Overlapping shifts for one employee produce a blocking finding; separate employees do not trigger that conflict.
- Inactive/offboarded employment episodes cannot be assigned.
- Missing mandatory qualification blocks; unconfigured optional qualification is reported distinctly.
- Coverage shortfall uses configured targets and exact time intervals; missing target data is NOT_CONFIGURED, not zero.
- Accepted availability conflict requires explicit reasoned override; pending request does not masquerade as accepted.
- Unconfigured or expired working-time rules produce HUMAN_REVIEW / NOT_CONFIGURED, never PASS.
- DST gap/overlap inputs are rejected or explicitly disambiguated and round-trip in the venue timezone.
- Concurrent roster edit between validation and publish returns CONFLICT and does not publish stale data.
- Concurrent publish attempts result in one publication and one audit event; idempotent replay does not duplicate events.
- Audit persistence failure rolls back the publication.
- Stale role, employment or rule revisions invalidate the validation result.
- No attendance is inferred from scheduled shifts; no mobile punch, payroll, external notification or real employee data path is introduced.

## Dependencies and next implementation slice

Prerequisites: verified Python persistence and roster revision model; authenticated principal; server-side venue resolution; manager roster-publish capability; CSRF/origin protection for browser mutations; transactional audit storage. Once those are inspected and tested, implement the pure validator first with synthetic fixtures, then bind it to a transaction-safe publish service. Do not expose a route until all prerequisites and negative tenant/RBAC tests pass.

## References reviewed 2026-12-30

- Belgian FPS Employment, Working time and rest periods: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and
- Belgian FPS Employment, normal working-time limits and reduction: https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/arbeidsduur-en-vermindering-van-arbeidsduur
- Official scope of Joint Committee 302: https://public-search.werk.belgie.be/website-download-service/responsability/30200/nl

These are design references, not legal advice or a venue-specific determination. Verify current applicable texts before enabling enforcement.
