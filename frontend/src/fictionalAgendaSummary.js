/** Presentation-only counts for a fictional roster day; never infer attendance. */
export function fictionalAgendaSummary(roster, drafts, dayIndex, date) {
  if (!Number.isInteger(dayIndex) || dayIndex < 0 || dayIndex > 6 ||
      typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
      !Array.isArray(drafts)) throw new TypeError('Invalid agenda selection');
  const unpublished = drafts.filter(d => d?.date === date).length;
  if (roster === null) return { planned: null, unpublished };
  if (!Array.isArray(roster) || roster.some(person => !Array.isArray(person?.shifts) || person.shifts.length !== 7)) {
    throw new TypeError('Invalid fictional roster');
  }
  return { planned: roster.filter(person => Boolean(person.shifts[dayIndex])).length, unpublished };
}
