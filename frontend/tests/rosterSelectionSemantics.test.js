import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {weekDays} from '../src/demoRoster.js';

const source = readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');

test('selected day is a pressed navigation button, not falsely marked as today', () => {
  // Both the seven-day chart and agenda navigation must distinguish selection
  // from the actual Europe/Brussels calendar date.
  assert.equal((source.match(/aria-current=\{day\.key===today\?'date':undefined\} aria-pressed=\{day\.key===selectedDate\}/g) || []).length, 2);
  assert.doesNotMatch(source, /aria-current=\{day\.key===selectedDate\?'date':undefined\}/);
});

test('today and selected day can differ across an ISO week', () => {
  const days = weekDays('2026-11-30');
  const today = '2026-12-01';
  const selectedDate = '2026-12-03';
  assert.equal(days.filter(day => day.key === today).length, 1);
  assert.equal(days.filter(day => day.key === selectedDate).length, 1);
  assert.notEqual(today, selectedDate);
});
