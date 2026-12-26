import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {demoRoster,DEMO_WEEK} from '../src/demoRoster.js';

const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
const css=readFileSync(fileURLToPath(new URL('../src/weeklySchedule.css',import.meta.url)),'utf8');

test('fictional scheduled total is based on sample shifts, never attendance',()=>{
  const roster=demoRoster(DEMO_WEEK);
  const count=roster.reduce((total,person)=>total+person.shifts.filter(Boolean).length,0);
  assert.equal(count,20);
  assert.match(source,/fictionalScheduledCount = roster \? roster\.reduce\(\(count,person\)=>count\+person\.shifts\.filter\(Boolean\)\.length,0\) : null/);
  assert.match(source,/Example plans only · not attendance or confirmed staffing/);
});
test('weeks without example roster show unavailable, not zero scheduled',()=>{
  assert.equal(demoRoster('2027-01-04'),null);
  assert.match(source,/fictionalScheduledCount===null\?'Unavailable':fictionalScheduledCount/);
  assert.match(source,/actual staffing unknown/);
});
test('draft totals remain separate from scheduled totals and clearly unpublished',()=>{
  assert.match(source,/\{weekDrafts\.length\}<\/strong><span>Unpublished draft shifts/);
  assert.match(source,/Browser-only previews · not included in scheduled shifts/);
  assert.match(css,/\.roster-week-summary\{display:grid/);
  assert.match(css,/@media\(max-width:520px\)/);
});
