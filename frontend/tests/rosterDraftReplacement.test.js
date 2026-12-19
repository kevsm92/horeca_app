import test from 'node:test';
import assert from 'node:assert/strict';
import {createDemoShiftDraft,replaceDemoShiftDraft} from '../src/rosterDraft.js';

const people=[{id:'sofia',name:'Sofia'},{id:'noah',name:'Noah'}];
const make=(personId,date,start,end)=>createDemoShiftDraft({personId,date,start,end},people);

test('editing one browser-only draft preserves other drafts and changes its identity',()=>{
  const first=make('sofia','2026-12-01','09:00','17:00');
  const second=make('noah','2026-12-01','10:00','18:00');
  const original=[first,second];
  const result=replaceDemoShiftDraft(original,first.id,{
    personId:'sofia',date:'2026-12-02',start:'22:00',end:'02:00'
  },people);
  assert.notStrictEqual(result,original);
  assert.strictEqual(result[1],second);
  assert.strictEqual(original[0],first);
  assert.equal(result[0].date,'2026-12-02');
  assert.equal(result[0].overnight,true);
  assert.equal(result[0].source,'synthetic-draft');
  assert.notEqual(result[0].id,first.id);
});

test('editing to an identical existing draft fails without mutating either draft',()=>{
  const first=make('sofia','2026-12-01','09:00','17:00');
  const second=make('sofia','2026-12-01','10:00','18:00');
  const drafts=[first,second];
  assert.throws(()=>replaceDemoShiftDraft(drafts,first.id,{
    personId:second.personId,date:second.date,start:second.start,end:second.end
  },people),/Identical draft already exists/);
  assert.deepEqual(drafts,[first,second]);
});

test('editing with unchanged values is permitted; unknown drafts are rejected',()=>{
  const first=make('sofia','2026-12-01','09:00','17:00');
  assert.deepEqual(replaceDemoShiftDraft([first],first.id,{
    personId:first.personId,date:first.date,start:first.start,end:first.end
  },people),[first]);
  assert.throws(()=>replaceDemoShiftDraft([first],'missing',{
    personId:first.personId,date:first.date,start:first.start,end:first.end
  },people),/Draft no longer exists/);
});
