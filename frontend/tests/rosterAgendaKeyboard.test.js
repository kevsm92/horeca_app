import test from 'node:test';
import assert from 'node:assert/strict';
import {agendaDayForKey} from '../src/rosterAgendaKeyboard.js';

const days = ['2026-11-30','2026-12-01','2026-12-02','2026-12-03','2026-12-04','2026-12-05','2026-12-06'].map(key=>({key}));

test('agenda keyboard navigation moves, wraps and reaches week boundaries',()=>{
  assert.equal(agendaDayForKey(days,days[0].key,'ArrowLeft'),days[6].key);
  assert.equal(agendaDayForKey(days,days[6].key,'ArrowRight'),days[0].key);
  assert.equal(agendaDayForKey(days,days[2].key,'ArrowRight'),days[3].key);
  assert.equal(agendaDayForKey(days,days[2].key,'ArrowLeft'),days[1].key);
  assert.equal(agendaDayForKey(days,days[2].key,'Home'),days[0].key);
  assert.equal(agendaDayForKey(days,days[2].key,'End'),days[6].key);
});
test('unhandled keys and missing days do not change selection',()=>{
  assert.equal(agendaDayForKey(days,days[2].key,'Enter'),null);
  assert.equal(agendaDayForKey(days,'missing','Home'),null);
  assert.equal(agendaDayForKey([],days[0].key,'ArrowRight'),null);
  assert.equal(agendaDayForKey(null,days[0].key,'ArrowRight'),null);
});
