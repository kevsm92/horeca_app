# Manager weekly roster API — contract and security gate (2026-11-28)

Status: **design only**, not an implemented endpoint. Scope: GitHub issue #4, Python backend owner. This document does not imply that an authenticated Python HTTP service or roster storage was verified. Reconcile against the actual backend before implementing; do not add a second roster store.

## Proposed read contract

`GET /api/v1/manager/roster?week_start=YYYY-MM-DD` (Monday in venue-local Europe/Brussels calendar; reject non-Monday dates with 422). Return 401 without an authenticated session; 403 without the server-derived venue's `roster:read` manager grant. Never accept a client-supplied venue identifier or employee identity as an authority. Explicitly disable shared caching (`Cache-Control: private, no-store`). Responses use a versioned schema and do not contain wages, sick-leave reasons, contact details, or other HR-private fields.

Success response example, **fictional data only**:

```json
{
  "schema_version": 1,
  "venue_timezone": "Europe/Brussels",
  "week_start": "2026-11-23",
  "week_end_exclusive": "2026-11-30",
  "revision": 7,
  "generated_at": "2026-11-28T21:00:00Z",
  "data_status": "synthetic",
  "shifts": [
    {
      "shift_id": "shift-demo-001",
      "staff_display_name": "Example Cook",
      "station": "kitchen",
      "starts_at": "2026-11-28T17:00:00+01:00",
      "ends_at": "2026-11-29T01:00:00+01:00",
      "publication_status": "published"
    }
  ],
  "attendance": {
    "status": "unavailable",
    "reason": "kiosk_punch_feed_not_connected"
  }
}
```

No scheduled shift is evidence of clock-in. If punch records are later integrated, provide separately scoped, authenticated actual attendance with explicit freshness and provenance; do not synthesize presence from shift start time. If the underlying roster source is absent, return an explicit `503`/unavailable response, **not** an empty array masquerading as a verified roster. An actual empty published week may return `shifts: []` with `data_status: verified_empty`.

## Storage and mutation follow-up (not part of this design milestone)

Use tenant-owned staff/station/shift records with a stable shift ID, UTC instants, IANA venue timezone, and an integer per-week revision. A manager write must validate same-venue staff and station, positive duration, configured limits, overlap/conflict policy, and the caller's expected revision inside a single transaction; stale writes return 409 and do not partially publish. Draft and published states are distinct; publishing never triggers real notifications. Record actor, venue, previous/new revision, timestamp, and change summary in an append-only audit trail.

## Focused implementation acceptance checks

1. Unauthenticated GET => 401; non-manager => 403; authenticated manager receives only their own venue's shifts; attempts to pass another venue ID do not alter scope.
2. Monday validation, Brussels DST boundaries, and cross-midnight shifts preserve correct UTC instants and local day presentation.
3. Missing storage => unavailable, not zero; an intentionally empty published week is distinct from a failed read; no staff wages/absence details appear.
4. Two writes against the same expected revision: exactly one commits; the other returns 409; overlapping incompatible shifts and foreign-venue staff are rejected atomically.
5. Fictional fixtures only; no real clock-in inference, no mobile punch endpoint, no public deployment.

## Verification and handoff

At authoring, GitHub `develop` head was `37a20eebcfca43fb7e3c9907954801939e66b239`. Existing frontend weekly roster files were visible via that commit, but backend source paths were not established through the available file reads. No endpoint, test suite, or deployed service is claimed. Next run: locate Python app/SQLite roster module and prior domain tests, implement one read-only authenticated slice with focused 401/403/venue isolation tests, and update this document to distinguish verified from planned behavior.
