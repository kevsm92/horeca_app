# Shift-swap roster application: focused review — 2026-12-28

## Scope

One bounded review of the existing offline SQLite manager-approved shift-swap application path. This is not a new workflow implementation and does not expose an HTTP endpoint.

Inspected on `develop`:
- `backend/employee_shift_swap_apply_store.py`
- `backend/employee_shift_swap_manager_review_store.py`
- `backend/manager_shift_swap_review_history.py`
- `backend/manager_shift_swap_review_inbox.py`

## Findings

1. **Blocking Python syntax defect:** the conditional validating `manager_decision`, `recipient_decision`, and `roster_mutated` in `employee_shift_swap_apply_store.py` contains literal backslash-n text between expressions (rather than a source newline). As fetched, this makes the module fail Python parsing. The application path must not be treated as executable until corrected and compiled.
2. **No dedicated apply-store test module is present** in the inspected `backend/` test inventory. Existing shift-swap tests cover offer, inbox, review and other workflow pieces, but do not establish this roster mutation's transaction behavior.
3. **Eligibility checks remain incomplete:** the apply function checks roster overlap but does not itself demonstrate validation of recipient active membership, station qualification, approved availability, or minimum rest constraints. Those checks must be implemented or explicitly delegated to trusted, tested domain functions before enabling this operation.
4. **Review provenance cross-check:** application verifies an approval row exists but should also verify its reviewer identity matches the approved offer's manager decision actor and validate the stored review payload against its columns, consistent with the append-only review ledger.
5. **No HTTP exposure:** retain the offline-only boundary. A route is not authorized by this review; authenticated session, CSRF, venue derivation, capability enforcement, audit and negative tests remain prerequisites.

## Required next implementation slice

Correct the malformed conditional, then add a dedicated SQLite test module for the application transaction. At minimum verify:

- successful application moves exactly the offered shift to the accepting employee;
- roster revision increments exactly once and the offer transitions to `roster_changed`;
- actor, offer, venue, week, before/after revisions and UTC application instant are persisted in the append-only event;
- stale roster/offer revision, missing approval, rejected offer, participant self-application, cross-venue access and invalid timestamps fail closed;
- overlap, availability, station qualification and rest-rule violations block the transfer;
- injected failure after the roster update rolls back the roster, offer and event together;
- duplicate application and concurrent attempts cannot create a second roster change;
- review ledger actor and payload integrity are revalidated before mutation.

Use synthetic staff, shifts and venues only. Do not send employee notifications, touch attendance or payroll, or make external changes.

## Legal/configuration guardrail

Do not encode one universal working-time rule into the swap transaction. Determine the applicable Belgian joint committee, work regulations, contract and authorized flexibility regime for the venue. Official FPS Employment guidance explains that ordinary limits and rest rules have sectoral and regime-specific exceptions; the hospitality sector is generally associated with PC 302, but applicability must be verified for the employer. Sources reviewed 28 December 2026:

- FPS Employment, working time and rest periods: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and?id=39869
- FPS Employment, normal duration and minimum performance duration: https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/arbeidsduur-en-vermindering-van-arbeidsduur
- Official PC 302 scope: https://public-search.werk.belgie.be/website-download-service/responsability/30200/nl#page=1

The application should consume venue-configured, legally reviewed constraints and produce a human-reviewable reason when a transfer is refused. It must not infer misconduct or automatically penalize staff.

## Verification status

This is a source-review record, not a test report. No Python execution environment for the checked-out repository was available in this run; therefore no compilation, unit test, CI, or end-to-end pass is claimed. The syntax defect is a release blocker until repaired and tested.

## Delivery restrictions

Synthetic data only; €0 additional spend; no live integrations, notifications, payroll, public deployment or production staff data. Target branch is `develop`; `main` remains the reviewed stable branch and must not be modified by this task.
