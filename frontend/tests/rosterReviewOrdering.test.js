import test from 'node:test';
import assert from 'node:assert/strict';
import {sortedDemoReviewDrafts} from '../src/rosterAgenda.js';

test('fictional publishing review sorts by date, time, person and stable ID', () => {
  const drafts = [
    {id:'z',date:'2026-12-01',start:'09:00',personName:'Alex'},
    {id:'b',date:'2026-11-30',start:'17:00',personName:'Alex'},
    {id:'a',date:'2026-12-01',start:'09:00',personName:'Alex'},
    {id:'c',date:'2026-11-30',start:'08:00',personName:'Zoe'},
  ];
  assert.deepEqual(sortedDemoReviewDrafts(drafts).map(d=>d.id), ['c','b','a','z']);
  assert.deepEqual(drafts.map(d=>d.id), ['z','b','a','c'], 'React state must not be mutated');
});

test('fictional review handles empty list and rejects malformed list', () => {
  assert.deepEqual(sortedDemoReviewDrafts([]), []);
  assert.throws(() => sortedDemoReviewDrafts(null), TypeError);
});
