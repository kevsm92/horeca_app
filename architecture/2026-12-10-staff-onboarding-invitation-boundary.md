# 2026-12-10 — Staff onboarding invitation boundary

## Scope

One bounded workforce-foundation increment: define the trust boundary for linking a venue-scoped staff membership to a staff login. This is a design contract, not an implemented login or HTTP endpoint.

## Existing verified baseline

The develop branch contains `backend/staff_membership_lifecycle.py` and `backend/test_staff_membership_lifecycle.py`. The domain transition requires an authenticated principal, matching venue, manager/owner/HR-manager role, a specific capability, expected revision, event ID and timezone-aware server timestamp. Deactivation requires an approved reason category. Its module docstring explicitly delegates atomic persistence, event idempotency and membership-bound session revocation to the caller.

The current README states the operational metrics slice has no public HTTP endpoint and authentication, RBAC and venue resolution remain release-gated. No invitation or credential-issuance endpoint was verified in this inspection.

## Proposed invitation lifecycle contract

An invitation is a separate, short-lived capability to claim one pending membership. It is not a staff identity, password, session, or proof of employment.

Minimum record:
- opaque invitation ID;
- venue ID and pending membership ID;
- digest of a cryptographically random, single-use token (never persist or log the raw token);
- invited destination identifier in a separately protected field, if required;
- issuer actor ID and server-issued UTC timestamp;
- expiry timestamp, consumed/revoked timestamp and state;
- monotonically increasing revision.

States: `pending`, `consumed`, `revoked`, `expired`. No transition from consumed/revoked/expired back to pending. Expiry is evaluated against trusted server time, not client time.

## Required invariants

1. Only an authenticated venue manager with an explicit `staff.invitation.issue` capability may issue or revoke an invitation for a pending membership in the manager's server-resolved venue.
2. Token material is generated with a cryptographically secure random source; only a one-way digest is stored. Token values must be excluded from application logs, analytics, audit payloads and error messages.
3. Claim requires possession of the token, an unexpired pending invitation, a still-pending membership, and a verified destination challenge. Do not silently attach an account based only on a client-supplied staff or venue ID.
4. Consumption, membership activation, append-only audit event, and uniqueness/idempotency enforcement occur in one database transaction. Concurrent claims must result in exactly one success; all other attempts fail closed.
5. The invitation's venue and membership are loaded server-side from the digest lookup. Never accept a venue ID, role, capability, membership status or actor identity from the claim body.
6. Activation must still pass the existing membership transition policy and its capability/revision checks. Invitation possession does not grant manager permissions or permit role assignment.
7. Revoking/deactivating membership must revoke membership-bound sessions in the same transaction. Invitation revocation does not revoke unrelated venue memberships or sessions.
8. Responses must not disclose whether an email/destination, staff identity or invitation exists. Apply bounded request throttling before exposing any endpoint.
9. Reissue creates a new token/digest and revokes the prior pending invitation; it must not reactivate an expired or consumed token.
10. Keep delivery offline/mock until a separately approved, authenticated notification adapter exists. Never send real staff communications in this phase.

## Focused acceptance tests required before implementation is exposed

- unauthenticated issuer, wrong venue, staff-role issuer and missing capability are denied;
- token digest only is persisted; raw token is absent from logs/events/errors;
- expired, revoked, consumed, malformed and unknown tokens all fail closed;
- wrong destination challenge does not consume the invitation;
- replay after successful claim fails;
- two concurrent claims yield one activation and one audit event;
- membership revision conflict rolls back invitation consumption;
- client-supplied venue/role/status/actor fields cannot alter server-resolved context;
- deactivation revokes only sessions bound to that membership;
- all timestamps are server-generated and timezone-aware.

## Deferred / blocked

No invitation endpoint, account credential store, email delivery, public API, or live authentication flow is implemented by this document. Do not expose this contract until an authenticated Python HTTP application, session/CSRF controls, venue resolution, capability enforcement, transactional persistence and the focused tests exist. Do not create real accounts or send invitations. Synthetic identities only; €0 additional spend.

## Next dependency

Inspect the verified Python persistence and authentication boundary, then implement the token-digest persistence and atomic single-use claim service with concurrency tests before any route or UI integration.
