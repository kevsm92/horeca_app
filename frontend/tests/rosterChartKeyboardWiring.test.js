import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const source = readFileSync(new URL('../src/WeeklySchedule.jsx', import.meta.url), 'utf8');

test('staffing chart exposes keyboard navigation instructions and shortcuts', () => {
  assert.match(source, /Seven-day fictional staffing chart; use Left\/Right arrows or Home\/End/);
  assert.match(source, /aria-keyshortcuts="ArrowLeft ArrowRight Home End"/);
});

test('staffing chart uses existing tested day navigation helper and moves focus', () => {
  assert.match(source, /const chartDayRefs = useRef\(\{\}\)/);
  assert.match(source, /chartDayRefs\.current\[day\.key\]=node/);
  assert.match(source, /const target=agendaDayForKey\(days,day\.key,event\.key\)/);
  assert.match(source, /chartDayRefs\.current\[target\]\?\.focus\(\)/);
});
