import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');

test('chart has one keyboard stop per actionable day, not a redundant focusable group',()=>{
  assert.match(source, /className="roster-trend-bars" role="group" aria-label="Seven-day fictional staffing chart" aria-describedby="roster-chart-keyboard-help">/);
  assert.match(source, /className=\{"roster-trend-day"/);
  assert.match(source, /onKeyDown=\{event=>\{const target=agendaDayForKey\(days,day.key,event.key\)/);
  assert.match(source, /chartDayRefs.current\[target\]\?\.focus\(\)/);
  assert.match(source, /onClick=\{\(\)=>\{chooseDate\(day.key\);setView\('agenda'\);\}\}/);
});
