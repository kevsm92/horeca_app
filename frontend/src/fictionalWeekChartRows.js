/**
 * Browser-only roster chart counts. Drafts are never merged into scheduled
 * staffing, attendance or confirmed coverage.
 */
export function fictionalWeekChartRows(days, scheduledByDay, drafts) {
  if (!Array.isArray(days) || !Array.isArray(drafts)) {
    throw new TypeError('Expected calendar days and fictional drafts.');
  }
  const scheduled = scheduledByDay === null ? null : scheduledByDay;
  if (scheduled !== null && (!Array.isArray(scheduled) || scheduled.length !== days.length)) {
    throw new TypeError('Invalid fictional scheduled counts.');
  }
  return days.map((day, index) => {
    if (typeof day?.key !== 'string') throw new TypeError('Invalid calendar day.');
    const planned = scheduled === null ? null : scheduled[index]?.count;
    if (planned !== null && (!Number.isInteger(planned) || planned < 0)) {
      throw new TypeError('Invalid planned shift count.');
    }
    return Object.freeze({
      day,
      planned,
      unpublished: drafts.filter(draft => draft?.date === day.key).length
    });
  });
}
