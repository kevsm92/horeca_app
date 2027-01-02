import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {shiftWeek,weekForDate} from '../src/demoRoster.js';

test('next-week draft dates preserve weekday across month and year boundaries',()=>{
  for(const [date,expected] of [
    ['2026-11-27','2026-12-04'],
    ['2026-12-28','2027-01-04'],
    ['2028-02-25','2028-03-03'],
  ]){
    assert.equal(shiftWeek(date,1),expected);
    assert.equal(weekForDate(shiftWeek(date,1)),shiftWeek(weekForDate(date),1));
  }
});

test('copy to next week only prefills a fictional unpublished draft editor',()=>{
  const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
  assert.match(source,/Copy to next week<\/button>/);
  assert.match(source,/date:shiftWeek\(draft\.date,1\)/);
  assert.match(source,/setCopyDraft\(\{\.\.\.draft,id:'copy-next:'\+draft\.id,date:shiftWeek\(draft\.date,1\)\}\)/);
  assert.match(source,/Review the next-week date and shift times before adding this unpublished fictional draft/);
  assert.match(source,/Local preview only — not published or saved to a server/);
});
