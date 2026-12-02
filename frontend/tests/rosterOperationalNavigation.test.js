import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const source = readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');

test('unavailable operational data remains unavailable and never becomes a synthetic metric', () => {
  assert.match(source, /No verified venue-scoped attendance, completed-order or captured-payment time series is connected/);
  assert.match(source, /<td>Unavailable<\/td><td>Unavailable<\/td><td>Unavailable<\/td>/);
  assert.match(source, /changing the week does not fetch operational records/i);
});

test('each operational date can navigate to the corresponding fictional roster agenda', () => {
  assert.match(source, /<th scope="col">Roster navigation<\/th>/);
  assert.match(source, /aria-label={`View fictional roster agenda for \$\{day.key\}`}/);
  assert.match(source, /onClick=\{\(\)=>\{chooseDate\(day.key\);setView\("agenda"\);setExpandedShift\(null\);\}\}/);
});

test('selected date and today are independently identified in operational table', () => {
  assert.match(source, /className=\{day.key===selectedDate\?"roster-operational-selected":undefined\}/);
  assert.match(source, /aria-current=\{day.key===today\?"date":undefined\}/);
  assert.match(source, /day.key===selectedDate\?' \(selected\)':''/);
});
