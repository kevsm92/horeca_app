import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { weekForDate } from '../src/demoRoster.js';

test('invalid or cleared calendar values cannot become roster weeks', () => {
  for (const value of ['', '2026-02-30', '2026-13-01', 'not-a-date', '2026-11-29T12:00']) {
    assert.throws(() => weekForDate(value), TypeError);
  }
  assert.equal(weekForDate('2026-11-29'), '2026-11-23');
});

test('roster navigation validates before mutating either date or week', () => {
  const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');
  const handler=source.match(/function chooseDate\(value\)\{([\s\S]*?)\n  \}/)?.[1];
  assert.ok(handler, 'date selection handler exists');
  assert.match(handler, /try\s*\{\s*selectedWeek=weekForDate\(value\);\s*\}\s*catch\s*\{\s*return;\s*\}/);
  assert.ok(handler.indexOf('weekForDate(value)') < handler.indexOf('setSelectedDate(value)'));
  assert.ok(handler.indexOf('weekForDate(value)') < handler.indexOf('setWeek(selectedWeek)'));
});
