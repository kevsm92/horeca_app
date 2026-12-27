# 2026-12-27 — Manager correction inbox: canonical schema compatibility gate

Status: verified source inspection; documentation only. No inbox endpoint or query implementation is claimed.

## Why this increment is needed

The preceding manager inbox projection proposed filtering `pending_review` and `needs_information`, and excluding withdrawn requests. The current `develop` source does not yet support that state model consistently. Implementing that query against guessed states would either omit valid requests or misclassify records.

## Verified source state on develop

- `backend/time_record_corrections.py` persists SQLite rows in `time_correction_requests`. Its status CHECK constraint permits only `submitted`, `approved`, and `rejected`; rows carry `request_id`, `venue_id`, `staff_id`, `event_id`, `proposed_at`, `timezone`, `explanation`, `version`, and server-supplied `submitted_at`.
- The same module's decision flow performs a venue match, checks the manager grant callback, prohibits self-approval, and uses an expected-version compare-and-set. Decision and approved-adjustment tables have update/delete rejection triggers.
- `backend/attendance_correction_requests.py` defines a separate pure-domain proposal with `pending_review` and revision fields, but does not persist it.
- `backend/attendance_correction_decision.py` is also a pure-domain transition; its caller is responsible for atomic persistence.
- `backend/employee_attendance_correction_read.py` projects only a staff member's own requests from caller-provided mappings; it is not the manager inbox and is not an HTTP route.
- The current SQLite correction request table has no `needs_information` or `withdrawn` state, and the inspected attendance correction code has no employee-withdrawal transition for this table. Availability-correction withdrawal is a distinct workflow and must not be assumed to apply to attendance corrections.

## Safe next implementation boundary

Before adding the manager inbox, select and document one canonical attendance-correction store. Do not merge the pure-domain `pending_review` vocabulary with the SQLite `submitted` vocabulary implicitly.

For the existing SQLite store, a first read-only slice can expose only rows with status `submitted`, ordered by (`submitted_at`, `request_id`), and can omit the manager's own staff ID. It must:
1. derive venue and manager identity from the authenticated server principal;
2. require an explicit venue-scoped correction-review grant on every page;
3. return an explicit allowlist only (request ID, staff display ID from the authorized roster, target event kind, submitted UTC instant, venue timezone, status, revision);
4. never include `explanation` in list rows; detail access needs a separate explicit permission;
5. bind any keyset cursor to venue, manager, filter, fixed upper time bound and last sort tuple, using an established signing-key facility rather than a hard-coded key;
6. treat cursor replay as read-only and re-evaluate current request status so decided requests are not represented as actionable;
7. record access metadata without copying explanations into general logs.

Do not invent a `needs_information` state or withdrawal flag until a persisted, audited transition and migration exist. Do not add a generic manager-role shortcut.

## Focused acceptance tests before implementation

- authorized manager sees only submitted requests from their venue;
- missing explicit grant is denied;
- foreign-venue IDs and cursors reveal no record existence;
- manager cannot review their own request;
- approved/rejected requests are absent from the actionable inbox;
- stable ordering for equal submitted timestamps has no duplicates or omissions;
- cursor tampering and cross-venue replay fail closed;
- response allowlist excludes explanation, payroll, absence/health, kiosk secrets and unrelated profile fields;
- reading does not mutate request version, status, decisions or adjustments;
- concurrent decisions remove requests from subsequent actionable reads.

## Verification and constraints

Inspected remote `develop` at `5f0ab6a1070fe8def2b8b5caf6f1787c6cc6e936` and the referenced Python source/test files. This is a source-state clarification, not executable implementation. No test command was run in this environment, so no test pass is claimed. Keep all routes private/offline until session, CSRF, venue isolation and explicit RBAC are verified.

Synthetic data only. €0 additional spend. No staff communications, payroll effects, production data, public endpoint, payment activation or deployment.