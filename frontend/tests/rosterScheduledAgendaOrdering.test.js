import test from 'node:test';
import assert from 'node:assert/strict';
import {sortedDemoAgendaShifts} from '../src/rosterAgenda.js';

const person=(id,name,time)=>({id,name,shifts:[time?{time}:null]});

test('fictional scheduled agenda sorts by start, name and stable ID without mutation',()=>{
  const roster=[person('z','Mila','16:00–23:00'),person('b','Sofia','09:00–17:00'),person('a','Sofia','09:00–18:00'),person('x','Noah',null)];
  assert.deepEqual(sortedDemoAgendaShifts(roster,0).map(person=>person.id),['a','b','z']);
  assert.deepEqual(roster.map(person=>person.id),['z','b','a','x']);
});

test('missing scheduled day stays empty; invalid input fails closed',()=>{
  assert.deepEqual(sortedDemoAgendaShifts([],3),[]);
  assert.throws(()=>sortedDemoAgendaShifts([],7),TypeError);
  assert.throws(()=>sortedDemoAgendaShifts(null,0),TypeError);
});
