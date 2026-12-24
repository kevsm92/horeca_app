/**
 * Structural validator for the proposed recurring-availability JSON read model.
 *
 * The Python storage module is not an HTTP endpoint. This parser does not
 * calculate recurrence, date applicability, DST, conflicts, or scheduling
 * decisions; those remain Python domain responsibilities.
 */
const DATE_PATTERN = /^\\d{4}-\\d{2}-\\d{2}$/;
const TIME_PATTERN = /^(?:[01]\\d|2[0-3]):[0-5]\\d$/;

function isIsoDate(value) {
  if (typeof value !== "string" || !DATE_PATTERN.test(value)) return false;
  const parsed = new Date(value + "T00:00:00.000Z");
  return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
}

function isTimeZone(value) {
  if (typeof value !== "string" || !value.trim()) return false;
  try {
    new Intl.DateTimeFormat("en", { timeZone: value }).format(0);
    return true;
  } catch {
    return false;
  }
}

/**
 * Validate a future version-1 JSON projection before it is rendered.
 * expectedVenueId and expectedEmployeeId must come from trusted app context,
 * never from a user-editable control or query-string tenant selector.
 */
export function parseRecurringAvailabilityResponse(
  payload,
  { expectedVenueId, expectedEmployeeId } = {},
) {
  if (typeof expectedVenueId !== "string" || !expectedVenueId.trim() ||
      typeof expectedEmployeeId !== "string" || !expectedEmployeeId.trim()) {
    throw new TypeError("Trusted venue and employee context is required");
  }
  if (!payload || typeof payload !== "object" || Array.isArray(payload) ||
      payload.version !== "1" ||
      !payload.venue || payload.venue.id !== expectedVenueId ||
      !payload.employee || payload.employee.id !== expectedEmployeeId ||
      !isTimeZone(payload.timezone) ||
      !Array.isArray(payload.preferences)) {
    throw new TypeError("Invalid recurring availability response envelope");
  }

  const seen = new Set();
  const preferences = payload.preferences.map((item) => {
    if (!item || typeof item !== "object" || Array.isArray(item) ||
        typeof item.preference_id !== "string" || !item.preference_id.trim() ||
        seen.has(item.preference_id) ||
        !Number.isInteger(item.weekday) || item.weekday < 0 || item.weekday > 6 ||
        !TIME_PATTERN.test(item.local_start) || !TIME_PATTERN.test(item.local_end) ||
        item.local_end <= item.local_start ||
        !isTimeZone(item.timezone_name) ||
        !isIsoDate(item.starts_on) ||
        !(item.ends_on === null || (isIsoDate(item.ends_on) && item.ends_on >= item.starts_on)) ||
        typeof item.label !== "string" || item.label.length > 80 ||
        !["active", "revoked"].includes(item.status) ||
        !Number.isInteger(item.revision) || item.revision < 1) {
      throw new TypeError("Invalid recurring availability preference");
    }
    seen.add(item.preference_id);
    return Object.freeze({
      preferenceId: item.preference_id,
      weekday: item.weekday,
      localStart: item.local_start,
      localEnd: item.local_end,
      timezone: item.timezone_name,
      startsOn: item.starts_on,
      endsOn: item.ends_on,
      label: item.label,
      status: item.status,
      revision: item.revision,
    });
  });

  return Object.freeze({
    version: "1",
    venueId: payload.venue.id,
    employeeId: payload.employee.id,
    timezone: payload.timezone,
    preferences: Object.freeze(preferences),
  });
}
