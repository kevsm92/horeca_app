// Presentation-only ordering of synthetic draft previews; not a scheduling rule.
// Do not mutate React state or interpret drafts as published shifts.
export function sortedDemoAgendaDrafts(drafts, date) {
  if (!Array.isArray(drafts)) throw new TypeError('Expected fictional draft list');
  return drafts.filter(draft => draft.date === date).sort((a, b) =>
    a.start.localeCompare(b.start) || a.personName.localeCompare(b.personName) || a.id.localeCompare(b.id));
}

// Chronological presentation of fictional scheduled shifts; does not change assignments.
// The demo fixture stores times as HH:mm–HH:mm, including overnight labels.
export function sortedDemoAgendaShifts(roster, dayIndex) {
  if (!Array.isArray(roster) || !Number.isInteger(dayIndex) || dayIndex < 0 || dayIndex > 6) {
    throw new TypeError('Invalid fictional agenda input');
  }
  return roster.filter(person => person?.shifts?.[dayIndex]).sort((a, b) => {
    const start = person => person.shifts[dayIndex].time.slice(0, 5);
    return start(a).localeCompare(start(b)) || a.name.localeCompare(b.name) || a.id.localeCompare(b.id);
  });
}

// Deterministic presentation order for the fictional publishing review only.
// This does not validate conflicts, approve drafts, or change scheduling authority.
export function sortedDemoReviewDrafts(drafts) {
  if (!Array.isArray(drafts)) throw new TypeError('Expected fictional draft list');
  return [...drafts].sort((a,b) => a.date.localeCompare(b.date) ||
    a.start.localeCompare(b.start) || a.personName.localeCompare(b.personName) || a.id.localeCompare(b.id));
}
