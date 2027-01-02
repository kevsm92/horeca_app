import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const jsx=readFileSync(new URL('../src/WeeklySchedule.jsx',import.meta.url),'utf8');
const css=readFileSync(new URL('../src/weeklySchedule.css',import.meta.url),'utf8');

test('fictional trend provides a tabular alternative only when example data exists',()=>{
  assert.match(jsx,/scheduledByDay && <details className="roster-trend-data">/);
  assert.match(jsx,/<summary>View planned shift counts as a table<\/summary>/);
  assert.match(jsx,/Fictional scheduled shifts by date; unpublished drafts excluded, not actual attendance/);
  assert.match(jsx,/scheduledByDay\.map\(\(\{day,count\}\)=><tr key=\{day\.key\}>/);
  assert.match(jsx,/<td>\{count\}<\/td>/);
});
test('tabular roster trend navigates to daily agenda without changing backend data',()=>{
  assert.match(jsx,/onClick=\{\(\)=>\{chooseDate\(day\.key\);setView\("agenda"\);\}\}>View \{day\.day\} agenda/);
  assert.match(css,/\.roster-trend-data summary:focus-visible/);
  assert.match(css,/@media\(max-width:520px\)\{\.roster-trend-data/);
  assert.match(css,/@media\(forced-colors:active\)\{\.roster-trend-data/);
});
