import test from 'node:test';
import assert from 'node:assert/strict';
import {FICTIONAL_WEEKLY_ORDERS,fictionalOrderBarPercent,nextExampleDaySelection,fictionalOrderDayComparison} from '../src/fictionalOrderPattern.js';

test('fictional order chart has exactly seven ordered weekdays and immutable data',()=>{
  assert.deepEqual(FICTIONAL_WEEKLY_ORDERS.map(item=>item.day),['Mon','Tue','Wed','Thu','Fri','Sat','Sun']);
  assert.ok(Object.isFrozen(FICTIONAL_WEEKLY_ORDERS));
  assert.ok(FICTIONAL_WEEKLY_ORDERS.every(Object.isFrozen));
  assert.ok(FICTIONAL_WEEKLY_ORDERS.every(item=>Number.isInteger(item.count)&&item.count>=0));
});
test('illustrative bar heights are bounded and reject malformed values',()=>{
  assert.equal(fictionalOrderBarPercent(28),100);
  assert.equal(fictionalOrderBarPercent(0),0);
  assert.equal(fictionalOrderBarPercent(-1),0);
  assert.equal(fictionalOrderBarPercent(NaN),0);
  assert.equal(fictionalOrderBarPercent(Infinity),0);
  assert.equal(fictionalOrderBarPercent(999),100);
  assert.ok(fictionalOrderBarPercent(8)>0);
});

test('fictional chart day selection toggles and ignores unknown days',()=>{
  assert.equal(nextExampleDaySelection(null,'Mon'),'Mon');
  assert.equal(nextExampleDaySelection('Mon','Mon'),null);
  assert.equal(nextExampleDaySelection('Mon','Tue'),'Tue');
  assert.equal(nextExampleDaySelection('Tue','Invalid'),'Tue');
});

test('selected fictional day comparison is based only on seven fixed example days',()=>{
  const saturday=fictionalOrderDayComparison('Sat');
  assert.equal(saturday.count,28);
  assert.equal(saturday.weeklyTotal,116);
  assert.equal(saturday.weeklyAverage,116/7);
  assert.equal(saturday.difference,28-116/7);
  assert.ok(fictionalOrderDayComparison('Mon').difference<0);
  assert.equal(fictionalOrderDayComparison('Invalid'),null);
  assert.equal(fictionalOrderDayComparison(null),null);
});
