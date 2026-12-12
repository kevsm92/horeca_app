import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const source = readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');

test('manager operational KPIs never misrepresent fictional staffing as live metrics', () => {
  assert.match(source, /id="roster-operational-kpis-title"/);
  assert.match(source, /authenticated, venue-scoped Python API contract/);
  assert.match(source, /Scheduled shifts are not attendance/);
  assert.match(source, /Order value is not captured revenue/);
  assert.match(source, /No verified venue-scoped order-status feed/);
});

test('each unavailable live KPI has a visible explanatory label', () => {
  const panel = source.split('className="roster-operational-kpis"')[1]?.split('className="roster-trend"')[0];
  assert.ok(panel, 'manager KPI section exists before the fictional roster chart');
  assert.equal((panel.match(/<strong>Unavailable<\/strong>/g) || []).length, 3);
  for (const label of ['Actual staff attendance', 'Completed orders', 'Captured revenue']) {
    assert.ok(panel.includes(label), label);
  }
  assert.doesNotMatch(panel, /(?:setInterval|fetch\(|axios|WebSocket)/);
});
