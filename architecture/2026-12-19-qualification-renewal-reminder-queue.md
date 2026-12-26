# 2026-12-19 — Qualification renewal reminder queue contract

## Scope

Add a manager-visible, employee-transparent queue for qualifications approaching configured expiry. This is a reminder and planning aid only. It does not change station eligibility, verify evidence, certify competence, alter an existing shift, or trigger external communication.

## Inputs and authoritative ownership

- Read only verified qualification records and effective expiry from the venue-scoped qualification store.
- Resolve venue and actor from the authenticated server principal; never accept a client venue identifier as authority.
- Use qualification-definition reminder offsets; do not hardcode a universal expiry period.
- Use the venue IANA timezone for display and calendar grouping. Compare exact instants unless the credential definition explicitly specifies date-based expiry.
- Exclude revoked and superseded records. Unverified evidence must remain labelled unverified.

## Queue semantics

Each item contains membership reference, qualification code/title, status, expiry value, configured reminder window, and stable source revision. Statuses:
- UPCOMING: verified and inside a configured reminder window;
- EXPIRED: verified record passed its configured expiry boundary;
- UNVERIFIED: evidence awaits authorized review;
- NO_EXPIRY: policy explicitly has no expiry;
- POLICY_UNKNOWN: definition or reminder policy unavailable.

EXPIRED is a review signal, not a disciplinary finding. Do not infer negligence, deduct wages, lower employee scores, or automatically cancel shifts. Station eligibility remains governed by the separately approved qualification policy and human scheduling review.

## Deduplication and acknowledgement

- Queue identity is (venue_membership_id, qualification_record_id, reminder_policy_revision, reminder_window).
- Reads are side-effect free.
- An employee may acknowledge seeing a reminder; acknowledgement cannot renew, verify, extend, or alter a credential.
- A manager may mark a renewal follow-up planned with owner and due date. This is an operational task, not a credential transition.
- Policy revision creates a new queue identity; historical acknowledgement remains immutable.
- No email, SMS, push, or external provider is invoked.

## Access and privacy

- Employees see only their own qualification reminders and acknowledgement state.
- Managers with venue-scoped workforce planning access see minimum planning fields.
- Only a separately authorized verifier can access evidence or change verification state.
- Exclude medical/fitness documents, diagnosis, personal contact data, payroll data, and unrelated HR notes.
- Acknowledgement and manager follow-up record actor, server timestamp, venue, source revision and action append-only.

## Focused acceptance tests before implementation

1. Foreign-venue and unauthenticated requests fail closed.
2. Employee projection is restricted to authenticated employee memberships.
3. Manager queue requires explicit venue-scoped capability.
4. Reminder windows use current policy revision, including timezone boundary tests.
5. Expired, unverified, no-expiry and unknown-policy records remain distinct.
6. Revoked and superseded records do not generate active reminders.
7. Repeated reads/retries do not duplicate acknowledgements or follow-up tasks.
8. Acknowledgement cannot modify expiry, evidence status, eligibility, or station assignment.
9. Stale source revisions conflict rather than silently acknowledge changed records.
10. No outbound notification or automatic employment consequence occurs.

## Dependency and release gate

The exact-head Python CI history documents pytest collection/import instability. This contract adds no runtime code until qualification persistence and deterministic test-import baseline are verified. Next implementation slice: a pure deterministic queue projection over an authorized, already venue-filtered qualification snapshot, followed by timezone, status, deduplication and privacy tests.

Synthetic-only; no real employee evidence, external communication, payroll, deployment, or additional spend.
