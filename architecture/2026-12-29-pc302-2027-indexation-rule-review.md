# 2026-12-29 — PC 302 January 2027 wage-indexation rule review

## Scope

One narrow workforce/pay-readiness increment: capture the conflicting pre-effective-date evidence for the announced PC 302 wage indexation from 1 January 2027, and define the fail-closed rule-catalogue treatment. This is a research and configuration-readiness note only. It does not create a payroll calculator, wage entitlement, worker classification, or approved legal rule.

## Newly checked evidence (29 December 2026)

- Horeca Vlaanderen, **22 December 2026**, reports a 4.167% indexation for PC 302 from 1 January 2027, but explicitly says its 2027 scales are provisional and subject to definitive confirmation at the January 2027 Joint Committee meeting: https://www.horecavlaanderen.be/nieuws/nieuwe-loonbaremas-in-de-horecasector-voor-2027
- The Guidea minimum-wage page currently repeats 4.167% and the same pending-confirmation caveat; it also notes that flexi-job pay follows a separate index mechanism and is not covered by this fixed-wage indexation: https://www.guidea.be/werknemer/minimumlonen
- A PC 302 employer/payroll information PDF dated **14 December 2026** describes 4.167% from 1 January 2027 and says the cent-index legislation applies to scale wages where the previous full-time monthly base wage is at most €4,000: https://www.synova.be/sites/default/files/media/files/2026-12/302%20Indexation%20BIL%202027.pdf
- A separately published calculation page reports **4.171%**, based on its reading of the sector CBA index formula, and explains that the cent-index treatment above €4,000 can alter the applied result: https://www.eindejaarspremie.be/pc-302
- The FPS Employment's minimum-wage database currently surfaced the PC 302 entry effective 1 September 2026, not a confirmed 1 January 2027 record in the search result: https://www.salairesminimums.be/document.html?jcId=ceaa4cb322cc4933bdb1b933335760ee&lang=nl
- The official FPS Employment page identifies PC 302 as the joint committee for hotel, restaurant and café employers and workers. A venue's actual classification must still be verified; do not infer PC 302 solely from a product label or venue name: https://public-search.werk.belgie.be/website-download-service/responsability/30200/nl

## Decision for HORECA rule configuration

**Do not load 4.167% or 4.171% as an approved executable rate yet.** The sources disagree, and the sector's own published guidance is provisional pending the January 2027 Joint Committee confirmation. Keep a candidate rule in a non-executable review state until the definitive committee/CBA notice and applicable official minimum-wage database entry are checked.

The candidate record should preserve:

- jurisdiction = Belgium; sector = PC 302 only after venue classification is verified;
- rule kind = annual fixed-wage indexation, distinct from flexi-job indexation and other worker categories;
- proposed effective date = 2027-01-01;
- candidate percentage and source-specific value (do not collapse 4.167% and 4.171%);
- the cent-index threshold and its calculation basis as a separately reviewed condition, not an unconditional cap or multiplier;
- source URL, source publication date, retrieval timestamp, exact source revision/document, reviewer, review status, and supersession link;
- a clear legal-review-required / unconfirmed state until the authoritative value and worker-scope conditions are confirmed.

Do not apply a blanket percentage to every worker or every compensation component. Validate the employer's actual joint committee, employee category, fixed-wage versus flexi-job regime, full-time-equivalent reference basis, function category/seniority scale and any applicable collective agreement. Do not calculate net pay, deduct wages, or publish payslips from this reference record.

## Required future tests before activation

1. A rule effective 2027-01-01 is not selected for 2026-12-31 and is selected only after the rule has an approved review state.
2. An unverified venue sector or unknown worker category returns human review, never a PC 302 default.
3. Competing source candidates (4.167% and 4.171%) cannot both be approved for the same scope/date without explicit precedence and a documented legal decision.
4. Fixed-wage and flexi-job scopes remain disjoint; no fixed-wage percentage leaks into flexi-job calculations.
5. The cent-index condition is represented as an explicit, reviewed condition and cannot be applied using an unverified salary basis.
6. Historical estimates retain the rule revision and source provenance used at calculation time; later confirmation creates a new revision, not a rewrite.

## Verification and limitations

- This increment is documentation only; no executable code or test behavior changed.
- Current develop head before this write: 2b836bd3e2a0ba266aa3a6763a6573ca07dd5a4c. The latest Python Actions run for that exact head (run 1165, job 162658069757) failed during collection with **67 errors in 4.25 seconds**, exit code 2. The log shows failures across backend, prototypes, python, reference and workforce_rules import roots. No tests reached execution; this is a repository-wide collection blocker, not evidence that these 67 behaviors failed.
- This note records candidate evidence only. It is not legal advice or confirmation that any particular venue or employee is covered. Obtain the definitive January 2027 Joint Committee/CBA confirmation and qualified Belgian payroll/legal review before enabling calculations.
- Synthetic data only. No payroll output, real employee records, external communications, paid service, deployment or billing change.

## Next dependency

After the January 2027 Joint Committee confirmation, add the approved effective-dated rule revision and focused boundary/scope tests. Separately repair deterministic pytest collection before claiming repository-wide regression coverage.
