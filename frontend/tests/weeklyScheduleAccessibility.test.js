import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const scheduleSource = () => readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');

test('Today navigation uses the refreshed current date and announces it accessibly',()=>{
  const source=scheduleSource();
  assert.match(source,/aria-label=\{\`Go to today \\(\$\{today\}\)\`\}/);
  assert.match(source,/onClick=\{\(\)=>chooseDate\(today\)\}/);
});

test('weekly grid weekday headings expose and implement keyboard navigation without leaving the grid',()=>{
  const source=scheduleSource();
  assert.match(source,/id="roster-grid-keyboard-help"/);
  assert.match(source,/Focus a weekday heading, then use Left or Right Arrow to move between days, or Home and End for the first and last day/);
  assert.match(source,/aria-keyshortcuts="ArrowLeft ArrowRight Home End"/);
  assert.match(source,/agendaDayForKey\(days,d\.key,event\.key\)/);
  assert.match(source,/gridDayRefs\.current\[target\]\?\.focus\(\)/);
  assert.match(source,/onClick=\{\(\)=>\{chooseDate\(d\.key\);setView\("agenda"\);\}\}/);
});
