import test from "node:test";
import assert from "node:assert/strict";
import { parseRecurringAvailabilityResponse } from "../src/recurringAvailabilityContract.js";

const context = { expectedVenueId: "venue-demo", expectedEmployeeId: "employee-demo" };
const preference = {
  preference_id: "pref-1",
  weekday: 1,
  local_start: "09:00",
  local_end: "17:00",
  timezone_name: "Europe/Brussels",
  starts_on: "2026-12-01",
  ends_on: null,
  label: "Fictional availability",
  status: "active",
  revision: 1,
};
const payload = (overrides = {}) => ({
  version: "1",
  venue: { id: "venue-demo" },
  employee: { id: "employee-demo" },
  timezone: "Europe/Brussels",
  preferences: [preference],
  ...overrides,
});

test("normalizes a valid preference without changing its source revision", () => {
  const result = parseRecurringAvailabilityResponse(payload(), context);
  assert.equal(result.preferences[0].preferenceId, "pref-1");
  assert.equal(result.preferences[0].weekday, 1);
  assert.equal(result.preferences[0].revision, 1);
  assert.equal(result.preferences[0].status, "active");
});

test("preserves revoked records as provenance instead of presenting them as active", () => {
  const result = parseRecurringAvailabilityResponse(payload({
    preferences: [{ ...preference, status: "revoked", revision: 2 }],
  }), context);
  assert.equal(result.preferences[0].status, "revoked");
  assert.equal(result.preferences[0].revision, 2);
});

test("accepts an explicitly empty preference collection", () => {
  assert.deepEqual(parseRecurringAvailabilityResponse(payload({ preferences: [] }), context).preferences, []);
});

test("rejects a venue or employee mismatch against trusted application context", () => {
  assert.throws(() => parseRecurringAvailabilityResponse(payload({
    venue: { id: "other-venue" },
  }), context), /envelope/);
  assert.throws(() => parseRecurringAvailabilityResponse(payload({
    employee: { id: "other-employee" },
  }), context), /envelope/);
});

test("requires trusted venue and employee context", () => {
  assert.throws(() => parseRecurringAvailabilityResponse(payload()), /Trusted venue and employee/);
});

test("rejects malformed weekday, time, date, timezone, status and revision", () => {
  for (const patch of [
    { weekday: 7 },
    { local_start: "9:00" },
    { local_end: "08:00" },
    { starts_on: "2026-02-30" },
    { timezone_name: "Not/A_Timezone" },
    { status: "pending" },
    { revision: 0 },
  ]) {
    assert.throws(() => parseRecurringAvailabilityResponse(payload({
      preferences: [{ ...preference, ...patch }],
    }), context));
  }
});

test("rejects duplicate preference identities", () => {
  assert.throws(() => parseRecurringAvailabilityResponse(payload({
    preferences: [preference, { ...preference, weekday: 2 }],
  }), context), /preference/);
});

test("rejects unknown response versions", () => {
  assert.throws(() => parseRecurringAvailabilityResponse(payload({ version: "2" }), context), /envelope/);
});
