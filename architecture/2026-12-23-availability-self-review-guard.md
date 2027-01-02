# 2026-12-23 — Availability request self-review guard

## Increment delivered
The SQLite availability-request transition boundary now rejects terminal manager decisions (`accepted`, `declined`) when the event actor ID equals the request's staff ID. Employee withdrawal remains a distinct allowed transition. The guard executes before opening the write transaction, so the rejected operation cannot change request state, revision, or append an audit row.

A focused regression test exercises both terminal decisions and asserts the request remains pending at revision 1 with only its original submission audit event.

## Security boundary
This is persistence-level defence in depth, not a replacement for authenticated service authorization. The service must still derive actor and venue from the trusted session, check active venue membership and the `staff.availability.review` capability, and enforce the employee/manager role policy. The domain helper `backend/staff_availability.py` already contains a separate self-review check; the SQLite store now independently enforces the invariant if a caller bypasses that helper.

## Verification
- Source and test edits committed sequentially to `develop`.
- Focused pytest was **not run in this environment**: the available GitHub connector can inspect and write repository content but provides no local Python execution.
- No GitHub Actions run or status was returned for commit `4a884c2124858617ff8d1c294fb10d91a5fc12fc` at verification time. Therefore automated test success is **unverified** and this increment must not be treated as release-cleared.
- Synthetic identifiers only. No public API, real staff data, notifications, payroll actions, external services, spending, or deployment.

## Next dependency
Run `python -m pytest backend/test_availability_request_store.py` in the repository CI/development environment and verify the full suite. Then audit all service entry points for server-derived identity and capability checks before exposing availability review over HTTP.
