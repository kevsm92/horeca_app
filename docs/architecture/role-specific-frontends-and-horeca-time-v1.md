# HORECA role-specific frontends and HORECA Time architecture v1.1

Status: APPROVED ARCHITECTURE / IMPLEMENTATION BACKLOG
Date: 2026-11-23
Branch: develop
Constraints: synthetic data only, €0 incremental spending, no live payroll, real employee data, external communications, paid services, or real attendance capture.

## Decisions
- Role-specific React workspaces for floor/service, kitchen/bar, shift manager, owner/admin and limited personal staff self-service. Share UI components, identity, permission contracts and API client; do not create separate deployable frontends prematurely.
- HORECA Time is a separate modular monolith with separate Python API, SQLite database, kiosk frontend and deployment boundary. Main HORECA owns scheduling; Time owns actual attendance and corrections.
- Clock in, clock out and break punches occur **only on venue-bound shared kiosks**. No employee mobile punching. Optional staff portal can show history and submit corrections, but not punch.
- Only opening/closing, compliance and exception tasks; no generic tickets for routine table or kitchen work. Station/role assignment preferred, individual assignment when needed.
- Preserve existing main/develop branch policy, menu-first integration, €0 additional spend, synthetic fixtures and existing feature milestones.

## Role shells
- /floor: table map, reservations, POS and contextual station checks.
- /kitchen: KDS, prep states, allergens, critical safety exceptions.
- /manager: Who's Working Now (scheduled vs actual), coverage gaps, approvals, exception review.
- /admin: venue configuration, purchasing, reports, role management.
- /staff: personal schedule, read-only time history and correction requests.
- /time-kiosk: separately served application with venue-bound kiosk identity.

Backend authorization is authoritative. Roles grant capabilities, and each capability is restricted to the appropriate business/venue. Shared devices never inherit employee or manager sessions.

## Time domain and integrity
Entities: time_kiosks, time_employee_refs, attendance_events, attendance_sessions, break_intervals, time_correction_requests, time_correction_reviews, time_audit_events, time_outbox.
States: CLOCKED_OUT -> WORKING -> ON_BREAK -> WORKING -> CLOCKED_OUT.
Attendance is an append-only, server-timestamped event log; never overwrite punches. Corrections append reviewed adjustments. Unique event and idempotency keys prevent duplicate punches. Server rejects impossible transitions and overlapping open attendance sessions according to explicit policy. Use SQLite transactions and auditable reason codes.
Kiosk authentication combines provisioned device credential with staff PIN or authorized badge, with rate limiting, short-lived sessions, no exposure of PINs, inactivity reset, no employee data after completion, and device revocation. Offline punching must not silently create authoritative timestamps; initially fail closed with clear outage indication.

## Proposed APIs
POST /api/v1/time/kiosks/register (admin provision)
POST /api/v1/time/punches/clock-in
POST /api/v1/time/punches/break-start
POST /api/v1/time/punches/break-end
POST /api/v1/time/punches/clock-out
GET /api/v1/time/me/summary (read-only)
POST /api/v1/time/corrections
POST /api/v1/time/corrections/{id}/review
GET /api/v1/time/manager/attendance

The main app consumes versioned outbox events time.employee_clocked_in.v1, time.employee_break_started.v1, time.employee_break_ended.v1, time.employee_clocked_out.v1, time.attendance_corrected.v1. The projection exposes freshness; stale data is never presented as live attendance. No cross-database writes.

## Tasks
Opening/closing: shift- or station-triggered checklists.
Compliance: explicit measurements, evidence, required SOP revision and review; ticking complete is not proof of compliance.
Exceptions: deviations from normal operation with owner, urgency, resolution and audit history.
Avoid converting normal POS/KDS work into tasks. Pilot on synthetic flows and measure staff interaction overhead.

## Implementation integration
- 2026-11-24 to 26: role route/permission contracts and limited task taxonomy, only after checking existing implementations.
- 2026-11-27 to Dec: manager attendance projection and separate Time domain foundation.
- Dec 2026 to Jan 2027: synthetic kiosk punches, breaks, append-only events, corrections.
- Feb to Mar 2027: security, manager approvals, projection sync, checklist pilot.
- Apr to Jul 2027: integrate role-specific shells progressively around existing menu/tables/KDS contracts.
- Aug to Oct 2027: loyalty issue #2 remains a distinct late-2027 workstream.

## Acceptance tests
- Unauthorized roles/venues cannot see or mutate attendance.
- Kiosk can clock in/out and record breaks for synthetic staff; duplicate requests do not create duplicate events.
- Invalid transitions, PIN brute force, device revocation and stale projection fail safely.
- Employee correction requests and manager reviews are audited; raw punch history unchanged.
- No personal-device punch endpoint or real employee information.
- No paid services, external messages, official reporting or payroll transactions.
- Existing menu/table integrations and scheduled milestones remain unaffected.

Before any real use: Belgian labor/payroll/privacy and mandatory reporting review; no inference that Time punch equals Dimona declaration.

## Shift-triggered configurable task assignments (v1.2 extension)
**Purpose:** give an individually accountable set of opening/closing, compliance and exception tasks to the employee rostered for a qualifying shift, while keeping normal POS/KDS work out of the task engine.

### Configuration
A manager creates versioned `task_templates` and `task_template_items` scoped to business, venue, station, role/capability, shift kind (OPENING/CLOSING), effective dates and checklist revision. Examples: kitchen closer -> fryer condition and temperature reading, surface sanitation; dining-room opener -> arrange tables and place cutlery. Items define instruction/SOP link, due offset/window, type (CONFIRMATION, MEASUREMENT, EXCEPTION), required evidence, allowed value/unit and manager verification policy. Templates can be enabled, disabled or cloned per venue; edits apply to future assignments only.

### Assignment rules
The main HORECA scheduling service is the authority for planned shifts; HORECA Time remains authoritative only for attendance and does **not** own tasks. When a rostered shift is published/changed, the task service deterministically matches template version to venue, station, role and shift kind, then creates a `shift_checklist_instance` and per-item `task_assignments` tied to employee_id and shift_id. Idempotency key includes shift_id, template_revision and item_id. No duplicates on event replay. A published roster change triggers explicit reassignment/cancellation with audit trail; completed records remain attributable to the original actor. No automatic reassignment based solely on clock-in/out.

If a station has multiple qualifying staff, a manager-configured assignment policy determines a named owner, e.g. shift lead, named station assignment or explicit manager selection; never silently assign every task to everyone. Manager can delegate with reason and auditable event. A task is visible only to authorized employee(s) and venue managers.

### Lifecycle and evidence
PENDING -> IN_PROGRESS -> SUBMITTED -> VERIFIED (when required); alternatives BLOCKED, OVERDUE, CANCELLED, REOPENED. A simple setup confirmation may go directly from SUBMITTED to COMPLETED when policy allows. Store assigned_to, completed_by, completed_at server timestamp, reviewer, review time, original template revision, shift, venue, evidence, reason and immutable audit events. Completed-by may differ from assigned-to, with an explicit takeover/delegation record.
For measured safety tasks, capture actual numeric reading, unit, method, threshold/policy version, timestamp and any corrective action. A confirmation checkbox is not proof of acceptable temperature; out-of-range measurements create an exception requiring authorized review. Fryer temperature threshold must be defined by the venue's documented procedure; do not hardcode example temperatures as compliance rules.
Managers see per-shift, per-station and per-employee completion, missed checks, exceptions and verification queue. Personal task screen displays only a short checklist at appropriate opening/closing times; do not interrupt active service except for safety-critical exceptions.

### Proposed task domain tables
`task_templates`, `task_template_items`, `shift_checklist_instances`, `task_assignments`, `task_submissions`, `task_measurements`, `task_reviews`, `task_exceptions`, `task_audit_events`, `task_outbox`. Foreign reference to shift and employee IDs with business/venue authorization; versioned snapshots avoid retroactive template changes. The task domain belongs to main HORECA, not the separate Time database.

### Suggested API contracts
GET /api/v1/staff/me/shift-tasks
POST /api/v1/staff/tasks/{id}/submit
GET /api/v1/manager/shift-tasks?shift_id=...
POST /api/v1/manager/tasks/{id}/reassign
POST /api/v1/manager/tasks/{id}/review
GET/POST/PUT /api/v1/manager/task-templates (versioned, scoped, RBAC)
All mutations enforce idempotency, scope, version checks and audit events.

### Validation and rollout
Test synthetic kitchen closing and dining-room opening shifts, assignment determinism, template versioning, schedule change/reassignment, missed tasks, duplicate events, cross-tenant denial, numeric measurement validation and exception review. Introduce during Nov 24–26 task taxonomy work; add roster-triggered assignments alongside Nov 27–Dec workforce work; pilot Feb–Mar 2027. Do not activate real staff data, external notifications, paid services or actual compliance certification.

## Equipment noncompliance and conditional technician escalation (v1.3 extension)
When a staff member reports equipment failing a configured check (e.g. fryer does not reach documented target temperature), create an immutable, venue-scoped compliance/maintenance incident linked to the shift task, equipment asset, reporter, actual measurement, policy/SOP revision, timestamps and any immediate safety action. Reporting must be possible even if no checklist is due.

**Routing invariant:** notify the authorized shift/venue manager in all cases. If and only if an active, authorized technician assignment exists for that business/venue and equipment category, also create an in-app technician alert and technician work item. If no eligible technician exists, only the manager gets the initial notification and retains responsibility for external maintenance arrangements. Manager notification never depends on technician acknowledgement. An unassigned or inactive technician must not receive confidential venue alerts.

**Urgency and safety:** rules derive initial severity (NORMAL/HIGH/CRITICAL) from configured SOP/equipment criteria, with staff able to flag a suspected hazard. Technician may raise severity and mark urgent; authorized managers can also raise it. Safety-critical minimum severity cannot be downgraded without documented authorized review. For equipment with a suspected safety risk, display a clear out-of-service/hold instruction pending competent assessment; software must not claim physical isolation occurred unless a person records that action. No universal fryer temperature threshold is assumed.

**Lifecycle:** REPORTED -> ACKNOWLEDGED -> TRIAGED -> IN_REPAIR -> READY_FOR_RETEST -> VERIFIED -> CLOSED; alternate BLOCKED, REOPENED. Technician acknowledgement, manager acknowledgement, repair and return-to-service approval are separate events. A technician cannot unilaterally mark equipment safe for use unless explicitly authorized by policy. Retest and approved release are required when the equipment has been placed out of service. All transitions are RBAC- and venue-checked, timestamped and auditable.

**Notification behavior:** persistent in-app manager alert always; conditional in-app technician alert only when assigned. Deduplicate by incident_id and recipient. Track delivered/read/acknowledged separately. Escalate unacknowledged urgent incidents to authorized backup manager(s) using configurable local thresholds. Never automatically contact external services, SMS, email or push in prototype phase. If technician availability changes after creation, manager can explicitly reassign, with audit trail.

**Proposed entities:** equipment_assets, equipment_technician_assignments, compliance_incidents, incident_measurements, incident_actions, incident_assignments, incident_notifications, incident_reviews, incident_audit_events, incident_outbox. All scoped to tenant/venue. No real employee, technician or customer data in fixtures.

**Suggested endpoints:** POST /api/v1/staff/incidents; GET /api/v1/manager/incidents; POST /api/v1/manager/incidents/{id}/acknowledge; GET /api/v1/technician/incidents; POST /api/v1/technician/incidents/{id}/triage; POST /api/v1/incidents/{id}/actions; POST /api/v1/incidents/{id}/verify; POST /api/v1/incidents/{id}/close. Require idempotency, version checks, permission gates and auditable actions.

**Tests:** with technician configured -> manager and technician alerted; without technician -> manager only; inactive/cross-venue technician excluded; urgency can be raised but critical cannot silently be downgraded; duplicate report and notification events deduplicated; unacknowledged urgent incident escalates; repair does not auto-close or auto-release equipment; only authorized verifier can close; no paid service or external notifications.

**Roadmap:** include incident routing contracts in Nov 24–26 task work; add synthetic incident and manager/technician views during Feb–Mar 2027 checklist/exception pilot, without displacing menu-first or workforce milestones.


## Staff identity lifecycle and least-privilege access (2026-12-16 increment)

This section defines the first workforce-foundation boundary; it is a domain contract, not an assertion that login or an HTTP API is implemented.

### Identity and lifecycle
- A staff identity is a venue-scoped employment/person reference with an opaque stable ID. Keep authentication credentials in a separate identity store; never use email, phone, PIN or display name as a primary key.
- Lifecycle states: INVITED, ACTIVE, SUSPENDED, OFFBOARDED. Only an authorized manager may activate, suspend or offboard; each transition records actor, server timestamp, reason code and prior/new state in an append-only audit event.
- Offboarding revokes sessions and kiosk eligibility immediately, prevents new roster assignments, and preserves historical shift/attendance references. Do not cascade-delete operational history. Retention and erasure must follow a separately approved Belgian GDPR schedule.
- Rehire creates a new employment episode linked to the person reference; it does not reactivate old credentials or rewrite historical roles.

### Role grants
- Grants are scoped to a venue and effective interval, with capability names rather than UI labels. A grant records who issued it, when, expiry/revocation and reason.
- Default deny. A user may access only their own minimal profile and own permitted schedule/time records; manager capabilities are explicit and venue-scoped. HR-sensitive fields are separate capabilities and are not included in ordinary manager roster payloads.
- Resolve venue from the authenticated server-side principal. Never accept a client-supplied venue ID as authorization evidence. Reject ambiguous/missing venue context.
- Shared HORECA Time kiosks use provisioned device identity plus the separately approved staff verification step. A kiosk session is not an employee web session and must be cleared between workers.

### Security and privacy invariants for the implementation
1. Every read/write checks active identity, current venue membership, capability and effective grant interval on the server.
2. Suspended/offboarded identities cannot authenticate, punch, receive new assignments or access self-service; historical records remain attributable.
3. Role changes and revocations invalidate relevant sessions/capability caches; fail closed if revocation state cannot be checked.
4. Audit records contain actor reference, action, target reference, venue, server time and reason; avoid copying unnecessary personal data into logs.
5. No absence diagnosis, inferred performance score, continuous location or camera-derived employee monitoring is part of the staff identity model.
6. All fixtures remain explicitly synthetic. Belgian employment, sector CBA/CAO, works-council and GDPR review is required before real workforce onboarding or retention rules are enabled.

### Next implementation dependencies
Implement the identity/grant tables and pure authorization policy first, then test cross-venue denial, expired/revoked grants, offboarding session revocation and own-record access. Do not expose routes until authentication, CSRF/origin protection, venue resolution, RBAC and negative tests are verified.


## Staff onboarding invitation protocol (2026-12-20 increment)

**Scope:** define the safe, offline-first onboarding boundary before implementing employee login or exposing staff routes. This is a protocol specification only; the repository currently exposes no verified Python HTTP/auth implementation or test harness in the inspected paths.

### Invitation record and state machine
Store an opaque invitation ID, business/venue scope, intended employment-episode reference, invited-by actor, capability/role proposal, creation and expiry timestamps (UTC), token digest, consumed/revoked timestamps, and audit correlation ID. Never store or log the raw bearer token. States are PENDING, ACCEPTED, EXPIRED, REVOKED. Terminal states cannot return to PENDING; re-invitation creates a new record and token.

### Token and acceptance rules
- Generate at least 256 bits of cryptographically secure randomness. Deliver the raw token only through a separately approved channel; this milestone sends no email, SMS or external communication.
- Persist only a keyed digest (or a strong one-way digest with a server-held pepper); compare in constant time. Keep secrets outside source control and fail closed if the pepper is unavailable.
- Bind the invitation to exactly one business, venue, employment episode and proposed least-privilege grant. The client cannot choose or override those fields during acceptance.
- Acceptance requires an authenticated principal and explicit proof that the principal is the intended invitee through a separately approved identity-verification process. Do not equate possession of an invitation URL with verified employee identity.
- In one database transaction, verify PENDING state, expiry using server UTC time, unused token, active inviter authority and current venue authorization; create/attach the staff identity episode and proposed grant; consume the invitation; append audit events. A unique constraint on invitation consumption prevents concurrent double acceptance.
- Acceptance must not grant manager, HR-sensitive or kiosk-administration capabilities by default. A separate authorized manager grant action is required, with reason and effective interval.
- Revocation, expiry, inviter offboarding and venue membership removal invalidate pending invitations. A consumed invitation remains consumed even if the resulting identity is later suspended or offboarded.
- Responses must not disclose whether an arbitrary email/person exists. Rate-limit token attempts and return generic invalid/expired/revoked outcomes. Never include tokens in URLs persisted to analytics, referrers or logs; a future UI must use no-referrer handling and promptly exchange the token for a server-side pending session.

### Required focused test vectors before implementation is enabled
1. Valid pending invitation + verified intended principal -> one employment episode and least-privilege grant; invitation becomes ACCEPTED.
2. Same token replay -> rejected; exactly one episode/grant and one acceptance audit event remain.
3. Two concurrent acceptances -> exactly one transaction succeeds.
4. Expired, revoked, unknown or consumed token -> no identity/grant mutation and no existence disclosure.
5. Authenticated but wrong principal -> rejected without consuming the invitation.
6. Inviter loses venue authority or is offboarded before acceptance -> fail closed.
7. Client attempts to substitute venue, role, employee ID or employment episode -> ignored/rejected; server-bound values remain authoritative.
8. Missing digest pepper, audit write failure or transaction failure -> no partial identity/grant creation and no token consumption.
9. Ordinary invitation cannot grant HR, manager, payroll, inspector or kiosk-administration capabilities.
10. Logs, error bodies and audit metadata contain no raw token or unnecessary personal data.

### Implementation gate
Do not expose an onboarding endpoint until the Python persistence layer, authenticated principal, CSRF/origin protection for browser mutations, server-derived venue context, role-grant authorization and transactional audit storage are verified with negative tests. Until then this protocol remains design-only and synthetic; no credentials, invitations or real staff identities are created.


## Staff availability and shift-swap requests (2026-12-29 increment)

**Scope:** define the employee-initiated availability and shift-swap workflow as a separate request domain. This is a design increment only: no verified Python HTTP application, authenticated staff portal, or executable roster mutation service was available in the inspected repository paths, so no route is enabled and no real employee data is introduced.

### Availability requests
- Employees may submit, amend, or withdraw future availability windows for their own employment episode and venue. A request records the employee reference, venue, local date/time range, IANA venue timezone, recurrence end (if any), reason category chosen from a minimal non-sensitive set, submission timestamp (server UTC), and expected roster revision.
- Availability is a scheduling preference/input, not a time-off approval, contractual change, proof of absence, or guarantee that a shift will not be assigned. Keep leave/absence and HR-sensitive records in separately authorized domains.
- Reject invalid or ambiguous local times; preserve the submitted timezone and resolve DST gaps/overlaps explicitly. Do not silently reinterpret a nonexistent local time or collapse two distinct instants during a clock change.
- Managers can review requests only within their authorized venue. Decision states are PENDING, ACCEPTED, DECLINED, WITHDRAWN, SUPERSEDED. A decision stores reviewer, server timestamp, reason code and the roster revision considered. A decision never rewrites an already published shift.
- A later roster publication must revalidate current accepted availability and record any explicit manager override with reason; do not silently discard a conflict.

### Shift-swap requests
- A swap request references two existing published shift IDs in the same venue and their current revisions. The initiating employee must be assigned to one shift; the proposed colleague must be eligible for the other. Both employees must explicitly accept the exact proposed pair before a manager can approve it.
- Lifecycle: PROPOSED -> COUNTERPART_ACCEPTED -> MANAGER_APPROVED -> APPLIED; terminal alternatives DECLINED, WITHDRAWN, EXPIRED, CONFLICTED. Counteroffers create a new request/revision rather than mutating the original proposal.
- Apply both assignment changes atomically in one transaction using compare-and-swap on both shift revisions. Recheck active employment episodes, venue membership, role/station qualifications, overlap, capacity/coverage policy, configured rest rules and current published status immediately before commit. If either shift changed, was cancelled, or became ineligible, fail with CONFLICTED and leave both shifts untouched.
- Never let employee approval alone publish a roster change. Only a manager with the venue-scoped roster-publish capability can approve; approval and application are separately audited. No email, SMS, push or external communication is sent.
- Do not hardcode a universal Belgian rest/working-time validator. Legal limits and sectoral derogations depend on the applicable joint committee, contract and work-regulation context. Expose configured rule outcomes and unresolved review flags to an authorized manager; block only rules that have been legally configured and validated for that venue.

### Data minimization and authorization
- Employees can read and mutate only their own availability requests and swap proposals in which they are a participant. They cannot enumerate the venue roster or infer another employee's availability, leave reason, HR data or contact details.
- Managers receive only the minimum scheduling information needed to decide. Keep absence diagnosis and other health information out of this workflow.
- Derive venue and actor from the authenticated server principal, never request fields. Require CSRF/origin protection for browser mutations, idempotency keys, bounded request rates, audit writes in the same transaction, and optimistic revisions.
- Retain declined/withdrawn request provenance only under an approved retention schedule; provide correction/dispute handling without deleting immutable decision history.

### Focused acceptance tests before implementation
1. Employee A cannot read, amend or withdraw Employee B's availability or swap request.
2. A cross-venue counterpart or shift ID is rejected without revealing whether that ID exists.
3. A swap cannot proceed until both assigned employees accept the same request revision.
4. A manager without roster-publish capability cannot approve or apply a swap.
5. A changed shift revision, overlapping assignment, inactive employee or failed qualification check leaves both shifts unchanged.
6. Concurrent approvals yield at most one applied swap; replayed idempotency keys do not duplicate audit events.
7. DST gap and overlap inputs are rejected or explicitly disambiguated; round-trip storage preserves the intended instant and local representation.
8. Manager override of accepted availability is explicit, reasoned and auditable; published shifts are never silently rewritten.
9. API payloads and audit records contain no health diagnosis, personal contact data or unrelated HR fields.
10. No external notifications, payroll actions, mobile punches or paid integrations occur.

### Belgian working-time research guardrail
The Belgian FPS Employment currently describes general daily/weekly limits and rest/break rules while explicitly noting sectoral and other derogations; horeca-specific application must therefore be checked against the venue's joint committee, applicable collective agreements, work regulations and individual arrangements before an automated validator is enabled. Reference: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and and https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/rusttijden (reviewed 2026-12-29). These sources are design inputs, not a legal determination for any particular employer.


## Employee shift visibility and discrepancy workflow (2027-01-01 increment)

**Scope:** define the first employee-facing, read-only view of published shifts plus a safe way to report a roster discrepancy. This is a separate feature slice from availability preferences and shift swaps. It does not create an employee login, HTTP route, punch action, or notification integration.

### Published-shift read model
- A shift is visible to an employee only when its published roster revision assigns that shift to the employee's active employment episode at the same venue. Draft and unpublished roster changes are never exposed through this read model.
- Return only the employee's own shifts: opaque shift ID, venue-local date, start/end instants, IANA timezone, role/station display labels, publication revision, publication timestamp, and status. Exclude colleague names, contact details, pay rates, absence information, manager notes and internal staffing rationale.
- Preserve UTC instants and the venue IANA timezone. Render the local date/time from those values; do not reconstruct an instant from a local clock string. For cross-midnight shifts, retain the actual end instant and show the end date explicitly. DST gaps/overlaps must be represented by unambiguous instants and timezone offsets.
- A schedule acknowledgement is a receipt that the employee viewed a specific published revision. It is not consent to a contractual change, acceptance of a shift swap, proof of attendance, or waiver of a right to dispute. Acknowledgements are append-only and tied to employee, shift, revision and server timestamp. A later publication creates a new revision that may be acknowledged separately; it never rewrites the earlier receipt.
- If an employee has no published shifts in the selected range, return an explicit empty state. Do not mix draft shifts into an empty result or infer absence from the lack of a shift.

### Discrepancy report
- Employee may submit a minimal discrepancy report against one of their own published shift IDs and exact revision: category (wrong time, wrong role/station, duplicate, unavailable, other), optional short explanation, and server timestamp.
- Submission creates a review item; it does not mutate the roster, cancel the shift, mark the employee absent, or trigger discipline. The manager must resolve it through an authorized, reasoned, auditable decision or a new roster revision.
- States: OPEN, UNDER_REVIEW, RESOLVED, WITHDRAWN. Resolution records reviewer, timestamp, outcome and reason code. Keep the original report immutable; corrections append a new event.
- Employees can read their own reports and resolution only. Managers can read reports for their authorized venue. Do not expose other employees' reports or infer health/absence reasons.

### Authorization and integrity gates
- Derive employee, employment episode and venue from the authenticated server principal. Never accept employee or venue IDs from request payloads as authorization evidence.
- Require active identity and an effective venue-scoped self-service capability. Offboarded/suspended identities lose access while historical receipts and reports retain provenance under the approved retention schedule.
- Mutations require CSRF/origin protection, idempotency, rate limits, transactional audit writes and optimistic revision checks. Fail closed if identity, venue, permission or roster revision cannot be verified.
- Keep this read model separate from HORECA Time: it cannot clock in/out or start/end breaks. Attendance remains sourced only from approved venue-bound kiosk events, never from schedule acknowledgement or scheduled shift status.

### Focused acceptance tests before implementation
1. Employee A reads only their own published shifts; draft/unpublished shifts are excluded.
2. Employee A cannot retrieve Employee B's shift or discrepancy by guessing an opaque ID, including across venues.
3. Empty range returns an explicit empty collection, not an unavailable or absent status.
4. Cross-midnight and DST transition fixtures preserve exact UTC instants, venue timezone and displayed end date/offset.
5. Acknowledgement is bound to the exact publication revision; republishing does not rewrite or implicitly acknowledge the new revision.
6. Replayed acknowledgement/report idempotency keys create one receipt/report and one audit event.
7. A discrepancy report cannot mutate the shift or create an attendance event; only an authorized manager can resolve it.
8. Offboarded/suspended employee access is denied without deleting historical provenance.
9. Payloads exclude colleague details, pay, health/absence data and manager-only notes.
10. No mobile punch, external notification, payroll action, live employee data or paid dependency is introduced.

### Belgian employment research guardrail (reviewed 2027-01-01)
The FPS Employment explains that normal working-time limits and derogations depend on the applicable legal and sectoral context; the venue's joint committee, collective agreements, work regulations and individual arrangements must be established before encoding automated roster compliance decisions. The official FPS page describes general limits and sectoral exceptions: https://employment.belgium.be/en/themes/international/posting/working-conditions-be-respected-case-posting-belgium/working-time-and. PC 302 scope and current 2027 index information should be checked against the applicable official/sectoral instruments before wage or roster calculations; the ACV PC 302 2026–2027 index sheet reports a 4.167% indexation effective 2027-01-01, but is not a substitute for determining the employee's applicable classification and wage rules: https://www.hetacv.be/docs/default-source/acv-csc-docsitemap/6000-centrales/6330-acv-voeding-en-diensten---sporta-csc-alimentation-et-services---sporta/6430-sectoren-%28overzicht-met-links%29-secteurs-%28aper%C3%A7u-avec-liens%29/horeca---pc-302/lonen-2026.pdf. No legal conclusion or automatic compliance verdict is made here.
