import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {safeDemoDashboardMetrics} from '../src/dashboardMetrics.js';

const component=readFileSync(new URL('../src/ManagerOverview.jsx',import.meta.url),'utf8');
const css=readFileSync(new URL('../src/managerOverview.css',import.meta.url),'utf8');
const fixture={tables:[{id:'T1',seats:4,guests:2}],orders:[{status:'New'}],orderValueCents:1200};

test('manager overview renders separate labeled groups based on metric provenance',()=>{
  assert.match(component,/source:'demo',title:'Fictional venue snapshot'/);
  assert.match(component,/source:'unavailable',title:'Live operational metrics'/);
  assert.match(component,/metrics\.filter\(metric=>metric\.source===group\.source\)/);
  assert.match(component,/aria-labelledby=\{'manager-kpi-'\+group\.source\}/);
  assert.match(css,/\.manager-overview-kpi-groups\{display:grid/);
});

test('invalid fictional fixtures never cause unavailable operational metrics to appear as demo',()=>{
  const valid=safeDemoDashboardMetrics(fixture);
  assert.equal(valid.metrics.filter(m=>m.source==='demo').length,4);
  assert.equal(valid.metrics.filter(m=>m.source==='unavailable').length,4);
  const invalid=safeDemoDashboardMetrics({...fixture,tables:[{id:'T1',seats:2,guests:3}]});
  assert.equal(invalid.invalidDemoData,true);
  assert.equal(invalid.metrics.filter(m=>m.source==='demo').length,0);
  assert.equal(invalid.metrics.filter(m=>m.source==='unavailable').length,4);
  assert.match(component,/Fictional counts unavailable; no values inferred/);
});
