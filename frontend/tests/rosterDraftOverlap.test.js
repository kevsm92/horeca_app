import test from 'node:test';
import assert from 'node:assert/strict';
import {createDemoShiftDraft,overlappingDemoDraftPairs} from '../src/rosterDraft.js';

const people=[{id:'sofia',name:'Sofia'},{id:'noah',name:'Noah'}];
const make=(personId,date,start,end)=>createDemoShiftDraft({personId,date,start,end},people);
test('synthetic overlap preview detects same-day intersections but not touching endpoints',()=>{
  const a=make('sofia','2026-12-02','09:00','13:00');
  const b=make('sofia','2026-12-02','12:00','17:00');
  const c=make('sofia','2026-12-02','13:00','17:00');
  assert.deepEqual(overlappingDemoDraftPairs([a,b]),[[a.id,b.id]]);
  assert.deepEqual(overlappingDemoDraftPairs([a,c]),[]);
  assert.deepEqual(overlappingDemoDraftPairs([a,make('noah','2026-12-02','10:00','12:00')]),[]);
});
test('synthetic overlap preview covers overnight and next-day shifts',()=>{
  const overnight=make('sofia','2026-12-02','22:00','02:00');
  const next=make('sofia','2026-12-03','01:00','05:00');
  const after=make('sofia','2026-12-03','02:00','07:00');
  assert.deepEqual(overlappingDemoDraftPairs([overnight,next]),[[overnight.id,next.id]]);
  assert.deepEqual(overlappingDemoDraftPairs([overnight,after]),[]);
});
test('overlap preview does not mutate drafts and rejects invalid input',()=>{
  const drafts=Object.freeze([Object.freeze(make('sofia','2026-12-02','08:00','12:00'))]);
  assert.deepEqual(overlappingDemoDraftPairs(drafts),[]);
  assert.throws(()=>overlappingDemoDraftPairs(null),TypeError);
  assert.throws(()=>overlappingDemoDraftPairs([{personId:'sofia',date:'2026-02-30',start:'08:00',end:'12:00'}]),TypeError);
});
test('publishing review shows overlap warnings without enabling server writes',async()=>{
  const {readFileSync}=await import('node:fs');
  const {fileURLToPath}=await import('node:url');
  const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
  assert.match(source,/overlappingDemoDraftPairs\(drafts\)/);
  assert.match(source,/Possible overlap with another fictional draft/);
  assert.match(source,/including overnight shifts/);
  assert.match(source,/Publish shifts \(unavailable\)/);
  assert.match(source,/not an authoritative conflict check or approval/);
});
