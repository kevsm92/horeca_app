import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const component=readFileSync(new URL('../src/ManagerOverview.jsx',import.meta.url),'utf8');
const styles=readFileSync(new URL('../src/managerOverview.css',import.meta.url),'utf8');

test('fictional weekday chart offers keyboard-operable native buttons with selection state',()=>{
  assert.match(component,/className="manager-illustration-day"/);
  assert.match(component,/type="button" className="manager-illustration-day"/);
  assert.match(component,/aria-pressed=\{selectedExampleDay===day\}/);
  assert.match(component,/onClick=\{\(\)=>setSelectedExampleDay\(previous=>nextExampleDaySelection\(previous,day\)\)\}/);
});

test('selected example day is announced without implying live venue activity',()=>{
  assert.match(component,/className="manager-illustration-selection" role="status" aria-live="polite"/);
  assert.match(component,/Not actual venue activity/);
  assert.match(component,/Fictional example orders by weekday/);
});

test('selected chart day and keyboard focus remain visible in forced colors',()=>{
  assert.match(styles,/manager-illustration-day\[aria-pressed="true"\]/);
  assert.match(styles,/manager-illustration-day:focus-visible/);
  assert.match(styles,/@media\(forced-colors:active\)\{\.manager-illustration-day/);
});
