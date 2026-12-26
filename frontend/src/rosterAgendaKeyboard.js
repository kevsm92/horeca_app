// Keyboard movement for the seven-day fictional roster agenda.
// Pure UI navigation: no schedule edits, attendance inference or API calls.
export function agendaDayForKey(days, currentKey, key) {
  if (!Array.isArray(days) || days.length === 0) return null;
  const index = days.findIndex(day => day?.key === currentKey);
  if (index < 0) return null;
  let next;
  switch (key) {
    case 'ArrowRight': next = (index + 1) % days.length; break;
    case 'ArrowLeft': next = (index + days.length - 1) % days.length; break;
    case 'Home': next = 0; break;
    case 'End': next = days.length - 1; break;
    default: return null;
  }
  return days[next]?.key ?? null;
}
