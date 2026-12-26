# Workforce rules configuration — 2026-12-23

Status: design increment only; not a legal rules engine or payroll authorization.
Scope: effective-dated, venue/worker-applicable Belgian working-time rule metadata for later roster validation and labour estimates. Synthetic examples only.

## Why this increment

The workforce domain must not embed one universal Belgian/HORECA working-time constant. Applicable rules depend on the employer's principal activity, joint committee, worker category, contract, work arrangement, collective agreements and the effective date. The official FPS Employment update describes amendments effective 1 June 2026, including a change to the general minimum weekly part-time duration to one tenth, subject to exceptions. The RSZ 2026/4 instructions describe a specific HORECA voluntary-overtime arrangement and conditions. These are configuration inputs requiring employer/legal validation, not automatic conclusions for a venue.

## Rule record

A future persisted rule record should contain:

- `rule_id`: stable immutable identifier;
- `jurisdiction`: country and, where applicable, region;
- `sector_code`: explicitly verified joint committee (for example PC 302 only when confirmed);
- `worker_scope`: contract/category predicates, expressed as constrained enums rather than free-form executable code;
- `rule_kind`: working-time limit, rest, schedule notice, overtime quota, consent, or record-retention requirement;
- `parameters`: typed values with units and explicit conditions; never an untyped magic number;
- `effective_from` and `effective_until`: half-open date interval in Europe/Brussels legal-calendar interpretation;
- `source_url`, `source_published_at`, `retrieved_at`, `source_version`;
- `review_status`: `unreviewed`, `legal_review_required`, `approved_for_advisory`, or `withdrawn`;
- `reviewed_by_role`, `reviewed_at`, `review_note`;
- `supersedes_rule_id` for provenance, without destructive updates.

A venue configuration should separately record its claimed joint committee, evidence/reference, verifier, verification date and review expiry. Missing or conflicting classification means “rule applicability unknown”; do not silently select PC 302.

## Evaluation contract

1. Resolve venue and worker scope from trusted server-side records; never accept a client-supplied sector or rule ID as authority.
2. Select rules by jurisdiction, verified sector, worker scope and effective date.
3. Reject overlapping approved rules for the same scope and rule kind unless an explicit precedence relationship exists.
4. Return each evaluation with rule IDs, source/version, effective date, assumptions and status: `advisory_pass`, `advisory_warning`, `blocked_unknown_scope`, or `human_review_required`.
5. Do not calculate payroll deductions, impose penalties, reject a worker's timesheet, or publish a legally certified roster from this evaluator. Managers must review warnings; employees need a correction/dispute path.
6. Keep factual attendance events separate from schedules and availability. No mobile punch flow is authorized; kiosk-only attendance remains the boundary.
7. Preserve historical evaluations and rule provenance. Corrections create new revisions; they do not rewrite prior evidence.

## Verified research inputs (retrieved 2026-12-23)

- FPS Employment, “Modernisering van het arbeidsrecht vanaf 1 juni 2026” (update; includes the 1 June 2026 part-time minimum change): https://werk.belgie.be/nl/news/modernisering-van-het-arbeidsrecht-vanaf-1-juni-2026-nieuwe-maatregelen-die-uitvoering-geven
- Belgian RSZ, Administrative instructions 2026/4, HORECA overtime section (specific conditions and quota information): https://www.socialsecurity.be/employer/instructions/dmfa/nl/latest/instructions/salary/salary_exclusions/overtime_horeca.html
- FPS Employment, working time and rest periods (general principles and sector/joint-committee dependency): https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=38255

These sources are not a complete legal opinion. Sector CBA text, current consolidated legislation, worker-specific exceptions and the actual employer classification must be checked before enabling any rule. The HORECA overtime figures must not be generalized to all workers or treated as a payroll entitlement without checking all conditions (including any registered cash-register-system condition).

## Acceptance criteria for implementation

- [ ] Store immutable, effective-dated rule versions and source provenance.
- [ ] Require verified venue sector classification before sector-specific rules can apply.
- [ ] Reject overlapping rule scopes and ambiguous applicability.
- [ ] Test boundary dates immediately before/on/after an effective date.
- [ ] Test worker-scope and venue-scope mismatch fail-closed.
- [ ] Expose advisory-only status and human review in roster/labour interfaces.
- [ ] Keep employee correction/appeal and audit provenance separate from manager decisions.
- [ ] Do not add payroll submission, wage deduction, automatic discipline, or external communications.

Next dependency: implement the typed rule catalogue and deterministic effective-date resolver with synthetic PC 302 and unclassified-venue fixtures; add boundary and ambiguity tests before wiring advisory warnings into roster publication.