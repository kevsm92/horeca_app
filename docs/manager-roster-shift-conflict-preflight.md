# Weekly roster shift-conflict preflight (Python domain contract)

Status: design contract; this file does not claim that a validator or API exists.

Scope: one bounded prerequisite for manager-authorized roster create/edit/publish in issue #4. This contract covers assignment conflicts and reviewable working-time warnings only. It does not implement payroll, attendance, employee scoring, automatic sanctions, or a legal-compliance certificate.

## Inputs and trust boundary

A proposed shift contains a stable shift ID (for edits), venue ID, staff ID, station ID, timezone-aware start/end instants, and an expected venue roster revision. Resolve staff membership, station ownership, role grants, venue timezone, applicable work-pattern profile, and existing shifts from trusted server-side records. Never trust a client-supplied role, venue membership, rest-rule exception, or legal classification.

Reject naive timestamps, end <= start, unknown staff/stations, cross-venue references, and a stale expected revision. Convert to instants for overlap arithmetic while retaining the venue-local representation for display and statutory/work-pattern evaluation.

## Deterministic assignment conflicts

The following are blocking domain conflicts:

1. The staff member is not active in the selected venue or lacks the required position grant.
2. The station is not owned by the selected venue or is not enabled for the shift.
3. The proposed interval overlaps another published/committed shift for the same staff member. Use half-open intervals [start, end), so a shift ending exactly when another begins does not overlap.
4. The proposed shift ID belongs to another venue or another staff member.
5. The roster revision changed after the manager loaded the edit form.

A conflict response must identify the conflicting shift IDs only when the caller is authorized to see those records. Otherwise return a generic conflict. Do not silently shorten, move, delete, or overwrite another shift.

## Working-time review findings (not automatic legal adjudication)

Compute transparent factual findings from recorded intervals and the venue's configured applicable work-pattern profile:

- Inter-shift rest interval, including shifts crossing midnight.
- Consecutive work duration and recorded break intervals where available.
- Daily and weekly scheduled duration over the configured reference period.
- Work outside the employee's applicable published schedule or work-pattern bounds.
- Part-time variable-schedule notice/configuration prerequisites where the employee's contract/work rules require them.

Represent each finding as `clear`, `review_required`, or `not_assessable`, with the calculation window, source records, profile version, and a human-readable explanation. Missing contracts, collective-agreement configuration, work regulations, or reliable break records must yield `not_assessable`, never an assumed pass.

Do not hard-code a universal HORECA maximum or infer that a statutory exception applies. The Belgian FPS Employment describes an 11-consecutive-hour daily rest principle and a 35-consecutive-hour weekly interruption, while also describing exceptions including work with split periods (such as restaurants) and sector-level arrangements. Break duration and conditions can depend on sector/company collective agreements; the fallback rule described by the FPS applies only where no applicable collective agreement or royal decree sets the terms. The applicable joint committee and work regulations must therefore be configured and legally validated per employer/worker category.

A `review_required` finding is a prompt for an authorized manager/HR reviewer. It must not automatically block pay, reduce wages, penalize the worker, or create a disciplinary record. Any manager override must record the reviewer, timestamp, reason, profile version, original finding, and approved disposition. Do not allow the manager to rewrite the underlying shift facts to erase a finding.

## Atomic mutation and audit

Create/edit/publish must run in one database transaction:

1. Authenticate and authorize the manager for the server-derived venue.
2. Compare expected venue roster revision; return a conflict on mismatch.
3. Re-read all relevant staff shifts and trusted work-pattern profile versions.
4. Re-run blocking conflict checks and review calculations against the same snapshot.
5. Persist the shift mutation, new venue revision, and append-only audit event atomically.
6. Return the new revision and findings.

A failed transaction must leave both shift data and revision unchanged. Retry requires a fresh read and explicit manager action; never auto-rebase a conflicting roster edit.

## Minimum focused tests before implementation is considered safe

- Adjacent half-open intervals are accepted; overlapping intervals are rejected.
- Cross-midnight and timezone-offset intervals are compared by instant.
- DST transition weeks preserve the correct instant durations.
- Another venue's staff, station, or shift IDs cannot be used.
- A stale revision cannot overwrite a concurrent manager edit.
- Missing work-pattern/collective-agreement configuration returns `not_assessable`.
- A rest/break finding is reviewable and does not create an automatic penalty or wage adjustment.
- A manager override preserves the original finding and provenance.
- A failed write rolls back both mutation and revision.

## Public legal references checked 26 December 2026

- Belgian FPS Employment, working time and rest periods: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and
- Belgian FPS Employment, rest periods (Dutch): https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/rusttijden
- Belgian FPS Employment, part-time work (Dutch): https://werk.belgie.be/nl/themas/arbeidsreglementering/deeltijdse-arbeid

These are design references, not individualized legal advice. Before enabling warnings as operational controls, validate the employer's joint committee, collective agreements, employment contracts, work regulations, permitted derogations, and applicable notice rules with qualified Belgian employment counsel or the competent authority.
