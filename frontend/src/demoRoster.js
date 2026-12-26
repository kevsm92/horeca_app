// Fictional roster snapshots only. No attendance, authorization or persistence logic.
export const DEMO_WEEK = '2026-11-23';
const NEXT_WEEK = '2026-11-30';
const CURRENT_DEMO_WEEK = '2026-12-14';
const people = [
  {id:'sofia',name:'Sofia',role:'Floor lead',tone:'green',time:'11:00–19:00',days:[0,1,3,4,5]},
  {id:'noah',name:'Noah',role:'Chef',tone:'blue',time:'12:00–22:00',days:[1,2,3,4,5]},
  {id:'mila',name:'Mila',role:'Bartender',tone:'gold',time:'16:00–23:00',days:[0,3,4,5,6]},
  {id:'liam',name:'Liam',role:'Server',tone:'cyan',time:'11:00–19:00',days:[0,1,2,5,6]},
];
export function shiftWeek(week, offset) {
  const date = new Date(`${week}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + 7 * offset);
  return date.toISOString().slice(0,10);
}
export function weekDays(week) {
  return Array.from({length:7}, (_,i) => {
    const date = new Date(`${week}T12:00:00Z`);
    date.setUTCDate(date.getUTCDate()+i);
    return {key:date.toISOString().slice(0,10),day:new Intl.DateTimeFormat('en-BE',{weekday:'short',timeZone:'UTC'}).format(date),date:new Intl.DateTimeFormat('en-BE',{day:'numeric',month:'short',timeZone:'UTC'}).format(date)};
  });
}
export function demoRoster(week) {
  if (week !== DEMO_WEEK && week !== NEXT_WEEK && week !== CURRENT_DEMO_WEEK) return null;
  const currentWeekDays = [[0,1,3,4,6],[0,2,3,5,6],[1,2,3,4,5],[0,1,2,4,6]];
  const currentWeekTimes = ['09:00–17:00','10:00–20:00','17:00–00:30 (+1 day)','12:00–20:00'];
  return people.map(({days,time,...person},index) => ({...person,shifts:Array.from({length:7},(_,day) => {
    const planned = week === CURRENT_DEMO_WEEK
      ? currentWeekDays[index].includes(day)
      : days.includes(week === NEXT_WEEK ? (day+1)%7 : day);
    const shiftTime = week === CURRENT_DEMO_WEEK
      ? currentWeekTimes[index]
      : week === NEXT_WEEK && index === 2 ? '18:00–01:00 (+1 day)' : time;
    return planned ? {time:shiftTime} : null;
  })}));
}

// Calendar selection is a display concern, never a scheduling authority.
export function weekForDate(value) {
  if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))throw new TypeError('Invalid calendar date');
  const date=new Date(value+'T12:00:00Z');
  if(!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==value)throw new TypeError('Invalid calendar date');
  const mondayOffset=(date.getUTCDay()+6)%7;
  date.setUTCDate(date.getUTCDate()-mondayOffset);
  return date.toISOString().slice(0,10);
}

// Initial navigation follows the venue calendar, without inventing roster data.
// A date without a fictional fixture remains explicitly unavailable in the UI.
export function initialRosterDate(now = new Date()) {
  if (!(now instanceof Date) || !Number.isFinite(now.getTime())) throw new TypeError('Invalid instant');
  const parts = Object.fromEntries(new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Brussels', year: 'numeric', month: '2-digit', day: '2-digit'
  }).formatToParts(now).filter(part => part.type !== 'literal').map(part => [part.type, part.value]));
  return `${parts.year}-${parts.month}-${parts.day}`;
}

// A week can span two calendar years; always expose both full dates.
export function weekRangeLabel(days) {
  if (!Array.isArray(days) || days.length !== 7 ||
      days.some(day => !day || typeof day.key !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(day.key))) {
    throw new TypeError('Expected seven calendar days');
  }
  return `${days[0].key} – ${days[6].key}`;
}

// Move the selected calendar day without interpreting it as an authorized shift.
// UTC noon avoids DST rollover when navigating the venue's date-only calendar.
export function shiftRosterDay(value, offset) {
  weekForDate(value);
  if (!Number.isInteger(offset) || Math.abs(offset) > 366) throw new TypeError('Invalid day offset');
  const date = new Date(value + 'T12:00:00Z');
  date.setUTCDate(date.getUTCDate() + offset);
  return date.toISOString().slice(0, 10);
}

// Convert between an ISO week input and its Monday, without relying on local
// time zones. These values navigate fictional UI dates, never authorize shifts.
export function mondayForIsoWeek(value) {
  if (typeof value !== 'string' || !/^[0-9]{4}-W[0-9]{2}$/.test(value)) throw new TypeError('Invalid ISO week');
  const year = Number(value.slice(0, 4));
  const week = Number(value.slice(6));
  if (year < 1 || year > 9998 || week < 1 || week > 53) throw new TypeError('Invalid ISO week');
  const jan4 = new Date(Date.UTC(year, 0, 4, 12));
  jan4.setUTCDate(jan4.getUTCDate() - (jan4.getUTCDay() + 6) % 7 + (week - 1) * 7);
  const monday = jan4.toISOString().slice(0, 10);
  if (isoWeekForDate(monday) !== value) throw new TypeError('Invalid ISO week');
  return monday;
}

export function isoWeekForDate(value) {
  weekForDate(value);
  const thursday = new Date(value + 'T12:00:00Z');
  thursday.setUTCDate(thursday.getUTCDate() + 4 - (thursday.getUTCDay() || 7));
  const isoYear = thursday.getUTCFullYear();
  const jan1 = new Date(Date.UTC(isoYear, 0, 1, 12));
  const week = Math.ceil(((thursday - jan1) / 86400000 + 1) / 7);
  return String(isoYear).padStart(4, '0') + '-W' + String(week).padStart(2, '0');
}
