# Belgian HORECA workforce source register — 2027-01-02

Status: research/provenance input for the configurable workforce-policy domain. This register is not a legal rules engine, payroll calculation, legal opinion, or authorization to schedule or pay any worker.

## Scope and applicability

- The official FPS Employment description of Joint Committee 302 identifies the hotel industry and broadly includes hotels, restaurants, cafés, bars, snackbars, self-service and related paid food, drink and lodging establishments. Applicability must still be confirmed for the actual employer and worker; do not infer PC 302 from a product label alone.
- Keep policy profiles venue- and worker-category-specific, versioned, effective-dated, source-linked and explicitly approved by a qualified manager/adviser. A missing, expired, overlapping or unapproved profile must remain `needs_qualified_review`, never silently fall back to a generic rule.

## Current source observations (checked 2027-01-02)

1. **FPS Employment — Working time and rest periods**  
   https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=39869  
   The federal overview describes the Labour Act of 16 March 1971 and Public Holidays Act of 4 January 1974 as the legal framework. It states the general daily limit and describes exceptions/derogations. Treat the page as a starting point only: sector-specific collective agreements, work regulations, worker category and the exact derogation conditions must be checked before computing an individual schedule.

2. **FPS Employment — Working-time limits and reduction (Dutch)**  
   https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/arbeidsduur-en-vermindering-van-arbeidsduur  
   The official page describes the general minimum duration per work performance and the possibility of exceptions under royal decree or collective agreement. Do not hardcode a universal minimum shift duration without modelling the applicable exception and its provenance.

3. **FPS Social Security — Administrative instructions, horeca overtime**  
   https://www.socialsecurity.be/employer/instructions/dmfa/nl/latest/instructions/salary/salary_exclusions/overtime_horeca.html  
   The current administrative instructions describe changes under the Act of 18 May 2026 and Royal Decree of 9 July 2026, including horeca-specific non-recoverable and voluntary overtime quotas, with conditions including registered cash-register system use for the higher quota. These are conditional legal/payroll rules, not a blanket allowance. Store source version/effective date and require qualified validation before enabling calculations or exports.

4. **FPS Employment — PC 302 scope**  
   https://public-search.werk.belgie.be/website-download-service/responsability/30200/nl#page=1  
   The official committee description identifies PC 302 and its sector scope. Verify employer classification and applicable worker category before selecting a policy profile.

5. **Horeca sectoral guide (SIOD, 2024)**  
   https://www.siod.belgie.be/sites/default/files/Downloads/brochures%20horeca/2024_Horeca_employeurs_NL.pdf  
   Useful operational cross-check for employment obligations, part-time schedules and documentation. Because it is a 2024 guide, verify later legal amendments against current official sources.

## Product constraints

- Keep rules as reviewed, effective-dated configuration; do not embed a universal 38-hour/8-hour/11-hour template as the only possible profile.
- Do not calculate overtime, gross pay, allowances or deductions from incomplete records. Separate scheduled time, actual kiosk punches, break events, approved corrections and payroll interpretation.
- Missing punches, missing breaks, lateness and potential overtime are review flags only. No automatic penalties, wage deductions, employee scores or disciplinary conclusions.
- Absence records, when introduced, must store only the minimum category/status and dates needed for workflow; never collect a diagnosis or free-text medical details.
- Preserve employee access to own records, correction/appeal workflow, manager review, immutable provenance and venue RBAC. No mobile punch flow: attendance remains within the approved kiosk trust boundary.
- Any employee-facing estimate must be labelled an estimate and must not be presented as a payslip or payroll submission. Payroll exports remain mock-only until legal, security and explicit approval gates pass.
- Do not treat this register as proof that any particular rule applies to a particular worker. Before enabling production calculations, validate the actual PC/CBA, work regulations, contract, worker category, effective date and relevant derogations with qualified Belgian employment/payroll counsel or the competent social secretariat.

## Next dependencies

1. Map each applicable source to a reviewed policy-profile version and retain publication/effective dates.
2. Add a human-reviewed contract-rate and pay-estimate model only after the applicable category and source profile are approved.
3. Add absence categories/status and date-only workflows without diagnosis or medical narrative.
4. Keep calculations and exports disabled where provenance or applicability is unresolved.
