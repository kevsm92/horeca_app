import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {exampleDayForArrowKey,FICTIONAL_WEEKLY_ORDERS} from '../src/fictionalOrderPattern.js';

test('fictional weekday chart keyboard navigation wraps and supports Home/End',()=>{
  assert.equal(exampleDayForArrowKey('Mon','ArrowLeft'),'Sun');
  assert.equal(exampleDayForArrowKey('Sun','ArrowRight'),'Mon');
  assert.equal(exampleDayForArrowKey('Wed','Home'),'Mon');
  assert.equal(exampleDayForArrowKey('Wed','End'),'Sun');
  assert.equal(exampleDayForArrowKey('Wed','Enter'),null);
  assert.equal(exampleDayForArrowKey('invalid','ArrowLeft'),null);
  assert.deepEqual(FICTIONAL_WEEKLY_ORDERS.map(item=>item.day),['Mon','Tue','Wed','Thu','Fri','Sat','Sun']);
});

test('chart moves actual focus and selection without overriding native Enter/Space',()=>{
  const component=readFileSync(new URL('../src/ManagerOverview.jsx',import.meta.url),'utf8');
  assert.match(component,/onKeyDown=\{event=>\{const target=exampleDayForArrowKey\(day,event.key\)/);
  assert.match(component,/dayButtonRefs.current\[target\]\?\.focus\(\)/);
  assert.match(component,/setSelectedExampleDay\(target\)/);
  assert.match(component,/if\(target!==null\)\{event.preventDefault\(\)/);
  assert.match(component,/onClick=\{\(\)=>setSelectedExampleDay\(previous=>nextExampleDaySelection\(previous,day\)\)\}/);
});
