import test from 'node:test';
import assert from 'node:assert/strict';
import {fictionalWeekChartRows} from '../src/fictionalWeekChartRows.js';

const days=[{key:'2026-11-23',day:'Mon',date:'23 Nov'},{key:'2026-11-24',day:'Tue',date:'24 Nov'}];
test('keeps scheduled and unpublished fictional shifts separate',()=>{
  const drafts=[{date:days[0].key},{date:days[0].key},{date:'2026-12-01'}];
  const rows=fictionalWeekChartRows(days,[{day:days[0],count:1},{day:days[1],count:0}],drafts);
  assert.deepEqual(rows.map(row=>[row.planned,row.unpublished]),[[1,2],[0,0]]);
  assert.equal(drafts.length,3);
  assert.ok(Object.isFrozen(rows[0]));
});
test('unavailable schedule remains unknown rather than zero',()=>{
  assert.deepEqual(fictionalWeekChartRows(days,null,[{date:days[1].key}]).map(row=>[row.planned,row.unpublished]),[[null,0],[null,1]]);
});
test('rejects invalid counts and shapes',()=>{
  assert.throws(()=>fictionalWeekChartRows(days,[{day:days[0],count:-1},{day:days[1],count:0}],[]),TypeError);
  assert.throws(()=>fictionalWeekChartRows(days,[],[]),TypeError);
  assert.throws(()=>fictionalWeekChartRows(days,null,null),TypeError);
});

test('rejects duplicate calendar dates and mismatched scheduled day order',()=>{
  assert.throws(()=>fictionalWeekChartRows([days[0],days[0]],null,[]),TypeError);
  assert.throws(()=>fictionalWeekChartRows(days,[{day:days[1],count:2},{day:days[0],count:3}],[]),TypeError);
  assert.throws(()=>fictionalWeekChartRows(days,[{count:2},{count:3}],[]),TypeError);
});

// Regression: a draft-only week must remain visible without inventing planned staffing.
test('draft-only weeks retain unknown planned staffing and separate unpublished counts',()=>{
  const rows=fictionalWeekChartRows(days,null,[{date:days[0].key},{date:days[0].key}]);
  assert.deepEqual(rows.map(({planned,unpublished})=>({planned,unpublished})),[
    {planned:null,unpublished:2},{planned:null,unpublished:0}
  ]);
});

// A chart must not mistake a real zero in the fictional plan for missing data.
test('distinguishes zero planned shifts from unavailable planned shifts',()=>{
  const zero=fictionalWeekChartRows(days,[{day:days[0],count:0},{day:days[1],count:0}],[]);
  const unknown=fictionalWeekChartRows(days,null,[]);
  assert.deepEqual(zero.map(row=>row.planned),[0,0]);
  assert.deepEqual(unknown.map(row=>row.planned),[null,null]);
  assert.deepEqual(zero.map(row=>row.unpublished),[0,0]);
});
