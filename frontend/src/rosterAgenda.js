// Presentation-only ordering of synthetic draft previews; not a scheduling rule.
// Do not mutate React state or interpret drafts as published shifts.
export function sortedDemoAgendaDrafts(drafts, date) {
  if (!Array.isArray(drafts)) throw new TypeError('Expected fictional draft list');
  return drafts.filter(draft => draft.date === date).sort((a, b) =>
    a.start.localeCompare(b.start) || a.personName.localeCompare(b.personName) || a.id.localeCompare(b.id));
}
