# 2026-12-25 — Belgian workforce rule provenance for scheduling

## Scope

Define a safe, versioned rule-reference boundary for later roster, time-record and labour-cost features. This is an architecture increment only: it does not calculate legal compliance, reject a roster, determine overtime pay, or replace advice for the venue's actual joint committee and work regulations.

## Why this boundary is needed

Belgian working-time rules are not safely represented by one hard-coded "HORECA limit". The Federal Public Service Employment explains that the applicable weekly regime depends in part on the undertaking's joint committee and that sectoral collective agreements can set shorter limits. The RSZ's 2026/4 instructions separately describe changes to voluntary and non-recoverable horeca overtime. Sector guidance for PC 302 reports a 38-hour weekly norm, but individual arrangements, exceptions and current collective agreements still need verification.

## Rule-set record (proposed)

A persisted rule-set version should carry:

- stable `rule_set_id` and monotonically increasing `revision`;
- jurisdiction (Belgium), applicable joint committee (for example PC 302 only when verified), venue activity classification and covered worker/contract categories;
- `effective_from` and optional `effective_until` as calendar dates, plus publication/verification timestamps;
- source authority, source URL, source publication/update date and the exact provision/CBA identifier;
- a typed rule payload (daily/weekly limits, reference period, rest/break constraints, overtime categories and eligibility conditions), with units and explicit exception references;
- reviewer identity, approval state and a change reason; never silently overwrite an earlier version.

The roster evaluation input must resolve a rule-set version from verified venue/employment context. Client-supplied joint-committee IDs, contract classifications or effective dates are not authoritative.

## Runtime semantics

1. If venue classification, worker category, effective date or applicable CBA cannot be resolved, return `unverified` / `requires_human_review`; do not infer a generic PC 302 rule.
2. Keep legal constraints separate from venue preferences and internal staffing targets.
3. Preserve the rule-set revision and source provenance on every advisory result so a later reviewer can reproduce the decision.
4. Treat an advisory warning as a prompt for manager/HR review, not an automatic penalty, wage deduction, schedule cancellation or employee score.
5. Historical evaluations retain the rule version used at the time; a new rule version does not rewrite old records.
6. Do not expose privileged HR notes, health details or another employee's records through roster or employee self-service projections.

## Sources checked 2026-12-25

- Belgian FPS Employment, "Working time and rest periods": https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=38255 — general framework, daily/weekly limits and the need to identify the relevant joint committee.
- Belgian Social Security (RSZ), "Horeca overuren", Administrative Instructions 2026/4: https://www.socialsecurity.be/employer/instructions/dmfa/nl/latest/instructions/salary/salary_exclusions/overtime_horeca.html — 2026 changes for eligible horeca employers/workers and GKS-dependent limits.
- ACV, PC/CP 302 HORECA index and working-time summary (PDF dated 27 July 2026): https://www.hetacv.be/docs/default-source/acv-csc-docsitemap/6000-centrales/6330-acv-voeding-en-diensten---sporta-csc-alimentation-et-services---sporta/6430-sectoren-%28overzicht-met-links%29-secteurs-%28aper%C3%A7u-avec-liens%29/horeca---pc-302/lonen-2026.pdf — sector-level reference, not a substitute for checking the undertaking's classification and current CBA.

## Verification and limits

- Documentation review: all claims above are attributed to the linked sources; no universal venue-specific legal verdict is asserted.
- No code or executable tests changed in this increment.
- Follow-up implementation must add schema validation and tests for effective-date selection, missing classification, unknown contract categories, superseded revisions and immutable historical provenance.
- Before enabling calculations, obtain qualified Belgian social-law review for the actual venue, joint committee, contract categories and work regulations.

Synthetic examples only. No real employee data, payroll export, automatic sanctions, external communications, deployment or additional spending.
