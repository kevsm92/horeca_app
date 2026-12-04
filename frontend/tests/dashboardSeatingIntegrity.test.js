import test from 'node:test';
import assert from 'node:assert/strict';
import {demoDashboardMetrics,safeDemoDashboardMetrics} from '../src/dashboardMetrics.js';

const valid = () => ({
  tables:[{id:'T1',seats:4,guests:2},{id:'T2',seats:2,guests:0}],
  orders:[{status:'New'}],
  orderValueCents:1250,
});

test('manager demo cards accept physically possible synthetic seating',()=>{
  const metrics=demoDashboardMetrics(valid());
  assert.equal(metrics.find(metric=>metric.id==='occupied').value,'1 / 2');
  assert.equal(metrics.find(metric=>metric.id==='guests').value,'2');
  assert.equal(metrics.find(metric=>metric.id==='revenue').value,null);
});

test('impossible and duplicate synthetic tables cannot produce misleading KPIs',()=>{
  const cases=[
    [{id:'T1',seats:2,guests:3}],
    [{id:'T1',seats:0,guests:0}],
    [{id:'T1',seats:2,guests:-1}],
    [{id:'T1',seats:2.5,guests:1}],
    [{id:'T1',seats:2,guests:1},{id:'T1',seats:4,guests:0}],
    [{id:'',seats:2,guests:1}],
  ];
  for(const tables of cases){
    const input={...valid(),tables};
    assert.throws(()=>demoDashboardMetrics(input),TypeError);
    const result=safeDemoDashboardMetrics(input);
    assert.equal(result.invalidDemoData,true);
    assert.ok(result.metrics.every(metric=>metric.value==='Unavailable'));
    assert.ok(result.metrics.some(metric=>metric.id==='presence'));
  }
});
