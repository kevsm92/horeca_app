import test from 'node:test';
import assert from 'node:assert/strict';
import {sortedDemoAgendaDrafts} from '../src/rosterAgenda.js';

test('daily agenda sorts synthetic drafts by start, person, and stable id', () => {
  const drafts = [
    {id:'z',date:'2026-11-30',start:'18:00',personName:'Mila'},
    {id:'b',date:'2026-11-30',start:'09:00',personName:'Sofia'},
    {id:'a',date:'2026-11-30',start:'09:00',personName:'Sofia'},
    {id:'other',date:'2026-12-01',start:'08:00',personName:'Noah'},
  ];
  assert.deepEqual(sortedDemoAgendaDrafts(drafts,'2026-11-30').map(d=>d.id),['a','b','z']);
  assert.deepEqual(drafts.map(d=>d.id),['z','b','a','other']);
});
test('missing day remains empty, not an invented roster', () => {
  const drafts = Object.freeze([{id:'a',date:'2026-11-30',start:'09:00',personName:'Sofia'}]);
  assert.deepEqual(sortedDemoAgendaDrafts(drafts,'2026-12-02'),[]);
  assert.throws(()=>sortedDemoAgendaDrafts(null,'2026-11-30'),TypeError);
});
