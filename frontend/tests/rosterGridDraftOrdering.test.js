import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {sortedDemoAgendaDrafts} from '../src/rosterAgenda.js';

const jsx = readFileSync(new URL('../src/WeeklySchedule.jsx', import.meta.url), 'utf8');

test('weekly grid reuses chronological draft ordering from daily agenda', () => {
  assert.match(jsx, /const cellDrafts=sortedDemoAgendaDrafts\(drafts,days\[i\]\.key\)\.filter\(draft=>draft\.personId===person\.id\)/);
  const drafts = [
    {id:'z',date:'2026-11-30',start:'18:00',personId:'sofia',personName:'Sofia'},
    {id:'a',date:'2026-11-30',start:'09:00',personId:'noah',personName:'Noah'},
    {id:'b',date:'2026-11-30',start:'09:00',personId:'sofia',personName:'Sofia'},
    {id:'c',date:'2026-12-01',start:'08:00',personId:'sofia',personName:'Sofia'},
  ];
  const gridCell = sortedDemoAgendaDrafts(drafts,'2026-11-30').filter(d=>d.personId==='sofia');
  assert.deepEqual(gridCell.map(d=>d.id), ['b','z']);
  assert.deepEqual(drafts.map(d=>d.id), ['z','a','b','c']);
});
