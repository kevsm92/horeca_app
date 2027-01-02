import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { shiftWeek, weekForDate } from '../src/demoRoster.js';

test('week navigation preserves selected weekday across month and year boundaries', () => {
  for (const date of ['2026-11-29', '2026-12-31', '2027-01-01', '2028-02-29']) {
    const next = shiftWeek(date, 1);
    const previous = shiftWeek(date, -1);
    assert.equal(shiftWeek(next, -1), date);
    assert.equal(shiftWeek(previous, 1), date);
    assert.notEqual(weekForDate(next), weekForDate(date));
    assert.notEqual(weekForDate(previous), weekForDate(date));
    assert.equal(new Date(next + 'T12:00:00Z').getUTCDay(), new Date(date + 'T12:00:00Z').getUTCDay());
  }
});

test('roster arrows retain selected date offset rather than resetting to Monday', () => {
  const source = readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');
  for (const offset of [-1, 1]) {
    assert.ok(source.includes(`const next=shiftWeek(selectedDate,${offset});setWeek(weekForDate(next));setSelectedDate(next);`));
  }
  assert.doesNotMatch(source, /const next=shiftWeek\(week,[+-]?1\);setWeek\(next\);setSelectedDate\(next\)/);
});
