import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const source = readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');
const styles = readFileSync(fileURLToPath(new URL('../src/weeklySchedule.css', import.meta.url)), 'utf8');

test('planned shift chart marks today independently of selected agenda date', () => {
  assert.match(source, /day\.key===today\?" roster-trend-today":""/);
  assert.match(source, /day\.key===selectedDate\?'date':undefined/);
  assert.match(source, /day\.key===today&&<span className="roster-trend-today-label">Today<\/span>/);
  assert.match(source, /day\.key===today\?" \(today\)":""/);
});

test('tabular alternative identifies today and keeps fictional disclosure', () => {
  assert.match(source, /<th scope="row">\{day\.day\} \{day\.date\}\{day\.key===today\?" \(today\)":""\}<\/th>/);
  assert.match(source, /Fictional scheduled shifts by date; unpublished drafts excluded, not actual attendance/);
});

test('today marker is legible in forced-colors mode', () => {
  assert.match(styles, /\.roster-trend-day\.roster-trend-today\{/);
  assert.match(styles, /@media\(forced-colors:active\)\{\.roster-trend-day\.roster-trend-today\{border-color:Highlight;/);
});
