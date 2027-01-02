import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const scheduleSource = () => readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');

test('Today navigation uses the refreshed current date and announces it accessibly',()=>{
  const source=scheduleSource();
  assert.ok(source.includes('aria-label={`Go to today (${today})`}'));
  assert.ok(source.includes('onClick={()=>chooseDate(today)}'));
});

test('weekly grid weekday headings expose and implement keyboard navigation without leaving the grid',()=>{
  const source=scheduleSource();
  assert.ok(source.includes('id="roster-grid-keyboard-help"'));
  assert.ok(source.includes('Focus a weekday heading, then use Left or Right Arrow to move between days, or Home and End for the first and last day'));
  assert.ok(source.includes('aria-keyshortcuts="ArrowLeft ArrowRight Home End"'));
  assert.ok(source.includes('agendaDayForKey(days,d.key,event.key)'));
  assert.ok(source.includes('gridDayRefs.current[target]?.focus()'));
  assert.ok(source.includes('onClick={()=>{chooseDate(d.key);setView("agenda");}}'));
});
