import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const jsx = readFileSync(new URL('../src/WeeklySchedule.jsx', import.meta.url), 'utf8');
const css = readFileSync(new URL('../src/weeklySchedule.css', import.meta.url), 'utf8');

test('roster keeps distinct keyboard-accessible weekly and daily views', () => {
  assert.match(jsx, /aria-label="Schedule display"/);
  assert.match(jsx, /aria-pressed=\{view==='grid'\}/);
  assert.match(jsx, /aria-pressed=\{view==='agenda'\}/);
  assert.match(jsx, /sortedDemoAgendaShifts\(roster\|\|\[\],i\)/);
  assert.match(jsx, /sortedDemoAgendaDrafts\(drafts,day\.key\)/);
});

test('agenda and grid label synthetic schedules and unavailable real attendance', () => {
  assert.match(jsx, /Fictional roster · Europe\/Brussels · planned shifts only/);
  assert.match(jsx, /aria-expanded=\{expandedShift===key\}/);
  assert.match(jsx, /Actual staffing is unknown/);
  assert.match(jsx, /Unsaved fictional draft — not published/);
  assert.match(jsx, /Publishing is disabled/);
  assert.match(jsx, /Nothing here is sent to a server/);
});

test('agenda remains usable on small screens and forced colours', () => {
  assert.match(css, /grid-template-columns:repeat\(auto-fit,minmax\(min\(100%,245px\),1fr\)\)/);
  assert.match(css, /min-height:64px/);
  assert.match(css, /@media\(forced-colors:active\)/);
});


test('weekly grid scheduled shift controls announce staff, date, and fictional status', () => {
  assert.match(jsx, /aria-label=\{\`\$\{person\.name\}, \$\{person\.role\}, \$\{days\[i\]\.day\} \$\{days\[i\]\.date\}/);
  assert.match(jsx, /fictional scheduled shift\. \$\{expandedShift===rosterShiftKey/);
  assert.match(jsx, /aria-controls="roster-grid-detail"/);
});

test('daily agenda shift buttons announce staff, date, time and detail state', () => {
  assert.match(jsx, /aria-label=\{\`\$\{person\.name\}, \$\{person\.role\}, \$\{day\.day\} \$\{day\.date\}: \$\{shift\.time\}, fictional scheduled shift\./);
  assert.match(jsx, /\$\{expandedShift===key\?'Hide':'Show'\} details\./);
  assert.match(jsx, /aria-controls=\{'roster-agenda-detail-'\+key\}/);
});
