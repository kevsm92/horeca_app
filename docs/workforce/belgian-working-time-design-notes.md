# Belgian HORECA working-time rules — product design note

**Research checked:** 26 December 2026  
**Scope:** workforce scheduling and time-recording foundations for Belgian HORECA venues.  
**Status:** engineering reference, not legal advice or a compliance determination. Apply only after confirming the employer, worker category, applicable joint committee/CBA, work regulations, contract and any valid derogation.

## Product decisions

1. Store the venue's IANA timezone and each shift's local start/end plus resolved UTC instants. Preserve the entered local date, timezone and UTC offset so overnight shifts and daylight-saving transitions remain auditable.
2. Keep *planned roster*, *actual attendance punches*, *break events* and *manager corrections* as separate records. A scheduled shift never implies presence; a correction must retain the original event, actor, reason, approval and timestamp.
3. Do not encode one universal daily/weekly limit or automatically reject/penalize a shift. Rules depend on applicable legislation, joint committee agreements, worker category, work regulations and permitted derogations. Surface a human-review warning with the rule source and effective date.
4. Model policy as versioned, venue/employer-scoped configuration: applicable worker group, reference period, normal limits, permitted exceptions, notification/approval evidence, effective dates and legal-source reference. Keep policy evaluation advisory until independently validated.
5. Keep health information out of attendance records. Absence workflow stores only the minimum status/date information; no diagnosis. No automatic wage deductions, fines, disciplinary decisions or payroll submissions.

## Verified reference points (checked 2026-12-26)

- The Belgian Federal Public Service Employment describes the Labour Act of 16 March 1971 as the foundation for working-time and rest-period rules, and explains that normal limits have exceptions. Its general overview gives an eight-hour daily principle and describes circumstances in which daily limits may differ. The exact rule must be resolved against the worker and sector context.
- The FPS Employment's working-time page states that the general minimum duration of a work performance is three hours, subject to exceptions established by Royal Decree or collective agreement. Do not hard-code this as an unconditional validation rule.
- The 2026 HORECA joint-committee reference published by ACV-CSC lists a 38-hour weekly limit for PC/CP 302 and cites the relevant sector CBA; sector-specific averaging and exceptions require further checking.
- The Belgian social-security administration's 2026/4 instructions describe amendments to voluntary and non-recoverable HORECA overtime following the Law of 18 May 2026 and Royal Decree of 9 July 2026. These rules are time-sensitive and must be represented with effective dates and source provenance, not copied into permanent constants.

## Implementation safeguards

- No mobile punches: attendance capture remains kiosk-only under the approved product boundary.
- Require explicit venue scope and manager authorization for roster writes; use expected revisions for concurrent edits.
- Keep overtime, rest-period, missing-break and lateness indicators as factual review flags only. Never infer misconduct or automatically reduce pay.
- Provide employees a transparent record of their own shifts, punches, breaks and correction/appeal status when the authenticated employee portal is implemented.
- Before enabling payroll exports or compliance claims, obtain qualified Belgian employment-law/payroll review and verify the current PC 302 CBA, work regulations and individual derogations.

## Sources

- FPS Employment, “Working time and rest periods” (general framework): https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=39869
- FPS Employment, “Arbeidsduur en vermindering van arbeidsduur” (minimum performance and exceptions): https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/arbeidsduur-en-vermindering-van-arbeidsduur
- ACV-CSC, “Horeca — PC/CP 302: index, minimum wages and working time” (2026 reference): https://www.hetacv.be/docs/default-source/acv-csc-docsitemap/6000-centrales/6330-acv-voeding-en-diensten---sporta-csc-alimentation-et-services---sporta/6430-sectoren-%28overzicht-met-links%29-secteurs-%28aper%C3%A7u-avec-liens%29/horeca---pc-302/lonen-2026.pdf
- Belgian Social Security, “Administratieve instructies RSZ — 2026/4: Horeca overuren”: https://www.socialsecurity.be/employer/instructions/dmfa/nl/latest/instructions/salary/salary_exclusions/overtime_horeca.html

**Not covered:** complete analysis of all PC 302 CBAs, night/Sunday/holiday work, young workers, flexi-jobs, student work, variable part-time schedules, registered cash-register conditions, sectoral derogations, rest compensations, payroll/tax treatment or regional/local rules. These require a separately scoped legal review before automated policy enforcement.
